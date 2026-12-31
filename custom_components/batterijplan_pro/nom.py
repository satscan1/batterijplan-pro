"""Zero-on-the-meter regulation (NOM) for Batterijplan Pro: a PID regulator in velocity form (no Home Assistant imports).

It computes the battery set-point (W, positive = charge, negative = discharge) that keeps the grid power at a target (default
0 W). Pro uses it for self-consumption and for charging with solar surplus. In shadow mode the number is only SHOWN ("Pro would
now set the battery to ..."); it is sent to a battery only when steering is unlocked and switched on (executor.py / actuator.py).

error = target - grid power (positive: too little import, so charge more or discharge less)
step  = kp x (e - e1) + ki x e x (dt / idle) + kd x (e - 2 e1 + e2)        (e = damped error; velocity form, no integral wind-up)
A damped error and a damped output soften the reaction. Inside the hysteresis band nothing changes; between two changes at least
``idle_s`` seconds pass. The set-point is always held inside the power limits.

Tight regulation (own design): a LARGE error (more than ``ff_w``, about 150 W) is not walked away in small PI steps but taken in one jump (feed-forward):
the grid is the battery's own power plus the error, so the new set-point is ``measured battery power + error`` (error = target - grid; + charging), held inside the limits. After a jump the
battery needs a moment to follow, so the next jump waits ``settle_s`` (no hunting). A dip of the sun does not drop a charging battery to rest at once: the power that was there is held for
``dip_hold_s`` seconds, and only when the dip lasts the set-point follows (a battery that falls to zero and has to build up again costs minutes of feed-in). A SMALL error (inside ``ff_w``) is still
trimmed in parts of ``fine_gain`` (70 % of the error per step, outside the dead zone of 30 W around 0 W). Without a measured battery power (``bat_w`` None) the PI above does the work, as before.

Fast reaction plus damper : UP is fast, DOWN is damped. The jump above takes (almost) the whole difference at once. The damper stops overshoot and hunting in three ways:
(1) when the grid swings to the OTHER side shortly after a jump (``reversal_s``), only the fraction ``reversal_frac`` of that correction is taken; (2) the dead zone ``hysteresis_w`` around 0 W
(nothing changes inside it); (3) the set-point may fall back toward rest by at most ``rate_w_s`` watts per second (a load that stops does not drop the battery in one step), while it may rise at once.

Integrating part (own design, principles only): the fine trimming also keeps a running sum of the error (``bias``, W). The asked power is ``needed real power / eta + bias``; while the error stays
(a battery that gives less than the learned ratio, for example 93 % where 97 % is expected) the bias grows by ``ki_fine`` x error per second until the error is gone, so a lasting gap closes within ~10 s. The bias is limited
(``bias_max_w``), frozen inside the dead zone, during settle / dip hold and at the power limits (anti-windup), starts at zero after a reset and when the unit rests or changes direction, and is carried over when the learned ratio changes.
After a jump > ``settle_min_w`` the battery waits ``settle_s``; after a fine trimming step nothing waits.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class NomParams:
    target_w: float = 0.0
    hysteresis_w: float = 15.0  # dead zone around the internal aim: inside it nothing is sent and the running sum is frozen (23-11-2026)
    idle_s: float = 5.0
    kp: float = 0.3
    ki: float = 0.3
    kd: float = 0.1
    err_damp: float = 0.2  # fraction (the setting is in %)
    out_damp: float = 0.0
    ff_w: float = 150.0  # an error above this is taken in one jump (feed-forward); below it the PI trims
    settle_s: float = 3.0  # after a jump the battery needs this long to follow before the next jump
    dip_hold_s: float = 4.0  # a charging battery keeps its power this long when the sun dips (the set-point would fall to rest)
    min_w: float = 50.0  # below this power a unit rests (executor.MIN_W): a dip below it is the one that is held
    rate_w_s: float = 1000.0  # the set-point may fall back toward rest by at most this many W per second (up is not limited)
    reversal_frac: float = 0.5  # after a jump, a correction in the other direction within ``reversal_s`` is taken only by this fraction (overshoot damper)
    reversal_s: float = 15.0
    eta_seed: tuple[float | None, float | None] = (None, None)  # (charge, discharge): what the battery really gives of what is asked, learned (powerlearn); the regulator starts from it
    fine_gain: float = 0.9  # inside ``ff_w`` (but outside the dead zone) the set-point moves this part of the error per step: fine trimming without overshoot (was 0.7)
    ki_fine: float = 0.25  # fine trimming, integrating part: per second the running sum of the error (the bias, W) grows by this part of the error (23-11-2026)
    bias_max_w: float = 400.0  # the bias (the running sum) never exceeds this (nor 15 % of the real power: windup limit)
    settle_min_w: float = 50.0  # only a move bigger than this makes the battery wait (settle) and arms the overshoot damper; a fine trimming step does not
    # the regulation on the meter only (``step_meter``): a fixed round and a threshold for sending
    ronde_s: float = 5.0  # one step per round on the clock
    niet_voor: float = 0.0  # (1.2.1) the time from which every battery that works may be written again (0 = always: Marstek over RS485 or MQTT); never holds the regulator longer than one round extra
    drempel_w: float = 0.0  # a new set-point is only given out when it differs from the last one given out by more than this ...
    drempel_pct: float = 0.0  # ... AND by more than this part of it


@dataclass
class NomResult:
    setpoint_w: float  # + charge / - discharge
    error_w: float  # target - grid (raw)
    changed: bool
    held: str = ""  # "", "hysterese", "idle", "settle" (the battery is still following a jump) or "dip" (a short dip of the sun): why the set-point was kept
    jump: bool = False  # the set-point was taken in one jump (feed-forward)


ETA_MIN, ETA_MAX = 0.5, 1.15
ETA_STEADY_S = 6.0  # the ask has to be steady this long before the ratio real / asked is learned
ETA_MIN_ASK_W = 100.0
ETA_POWER_BANDS: tuple[tuple[float, float | None], ...] = ((0.0, 300.0), (300.0, 800.0), (800.0, None))  # W boundaries for eta learning; None = no upper limit
ETA_MAX_INFLATE = 0.15  # the eta correction may inflate the setpoint by at most this fraction of |real| (safety clamp: Z never structurally imports from the grid)


def _eta_band(power_w: float) -> int:
    a = abs(power_w)
    for i, (lo, hi) in enumerate(ETA_POWER_BANDS):
        if hi is None or a < hi:
            return i
    return len(ETA_POWER_BANDS) - 1


class NomRegulator:
    def __init__(self) -> None:
        self.eta: dict[int, float] = {1: 1.0, -1: 1.0}  # backward compat: the eta of the band in use (updated each step)
        self._eta_bands: dict[tuple[int, int], float] = {}  # (sgn, band_idx) -> ratio; missing = 1.0 (unlearned band uses no correction)
        self.eta_seeded = False
        self._bat_hist: list[tuple[float, float, float]] = []  # (time, battery W, asked W) of the last seconds
        self.hold_learn = False  # (23-11-2026) a working unit is near full / near empty or takes less than asked: what it gives then says nothing about the follow ratio, nothing is learned
        self.reset()

    def _get_eta(self, sgn: int, power_w: float) -> float:
        band = _eta_band(power_w)
        v = self._eta_bands.get((sgn, band))
        if v is not None:
            self.eta[sgn] = v
            return v
        self.eta[sgn] = 1.0
        return 1.0

    def ratio(self, power_w: float | None) -> float:
        """The learned ratio measured / asked for this direction and power band, without changing anything: the measured battery power (DC side) divided by it is the
        power in the terms of the ask (AC side). 1.0 while the band is not learned."""
        if not power_w:
            return 1.0
        v = self._eta_bands.get((1 if power_w > 0 else -1, _eta_band(power_w)), 1.0)
        return v if ETA_MIN <= v <= ETA_MAX else 1.0

    def seed(self, charge: float | None, discharge: float | None) -> None:
        """Once: start from the ratio Pro learned over the days (powerlearn). The seed goes into band 0 (low power, where it was learned); higher bands stay at 1.0 until learned online."""
        if self.eta_seeded:
            return
        self.eta_seeded = True
        for sgn, v in ((1, charge), (-1, discharge)):
            if v is not None and ETA_MIN <= float(v) <= ETA_MAX:
                self._eta_bands[(sgn, 0)] = float(v)
                self.eta[sgn] = float(v)

    def _learn_eta(self, now: float, bat_w: float) -> None:
        """Learn real / asked per power band while the ask and the battery are both steady over the last ``ETA_STEADY_S`` seconds."""
        if self.hold_learn:
            self._bat_hist = []
            return
        self._bat_hist = [x for x in self._bat_hist if now - x[0] <= ETA_STEADY_S] + [(now, bat_w, self.u)]
        hist = self._bat_hist
        if now - hist[0][0] < ETA_STEADY_S * 0.9 or (self.last_jump is not None and now - self.last_jump < 3.0):
            return
        us, bs = [x[2] for x in hist], [x[1] for x in hist]
        mean_u = sum(abs(u) for u in us) / len(us)
        if min(abs(u) for u in us) < ETA_MIN_ASK_W or max(us) - min(us) > max(30.0, 0.02 * mean_u) or max(bs) - min(bs) > max(40.0, 0.02 * mean_u) or (us[0] > 0) != (us[-1] > 0):  # (the fine trimming creeps a few watts per second: 2 % of the power is still steady)
            return
        obs = (sum(bs) / len(bs)) / (sum(us) / len(us))
        if not (0.4 <= obs <= 1.2):
            return
        sgn = 1 if us[-1] > 0 else -1
        band = _eta_band(sum(abs(u) for u in us) / len(us))
        key = (sgn, band)
        old = self._eta_bands.get(key, 1.0)
        self._eta_bands[key] = min(max(old + 0.4 * (obs - old), ETA_MIN), ETA_MAX)
        self.eta[sgn] = self._eta_bands[key]
        mean_bat = sum(bs) / len(bs)  # the ratio now explains (part of) the gap that the bias was covering: the bias gives that part back (never past zero); what the ratio adds on top is a real correction
        take = mean_bat * (1.0 / self._eta_bands[key] - 1.0 / old)
        if self.bias * take > 0:
            self.bias = self.bias - math.copysign(min(abs(take), abs(self.bias)), self.bias)

    def asked(self, real_w: float) -> float:
        """What has to be ASKED of a battery to get ``real_w`` out of it, with the learned ratio of that power band (a battery that gives 93 % of the ask is asked 7.5 % more), never more than 15 % over."""
        if real_w == 0:
            return 0.0
        eta = self._get_eta(1 if real_w >= 0 else -1, real_w)
        v = real_w / eta
        return real_w + math.copysign(min(abs(v - real_w), ETA_MAX_INFLATE * abs(real_w)), v - real_w) if v != real_w else real_w

    @property
    def out(self) -> float:
        """The set-point the regulator gives out: on the meter only the one sent (the threshold), else ``u``."""
        return self.sent if (self.meter and self.sent is not None) else self.u

    def apply(self, setpoint_w: float) -> None:
        """The set-point that was really used after the limits outside the regulator (surplus cap, state of charge, rules): the regulator continues from it, and the running sum does not wind up behind a limit."""
        if self.meter:  # (25-11-2026) on the meter only: compare with what was given out; a limit sets both the count and what was sent
            if self.sent is None or abs(self.sent - float(setpoint_w)) < 1.0:
                return
            self.pd_sum += float(setpoint_w) - self.u
            self.u = self.sent = float(setpoint_w)
            return
        cut = self.u - float(setpoint_w)
        if abs(cut) < 1.0:
            return
        if self.bias * cut > 0:
            self.bias -= math.copysign(min(abs(cut), abs(self.bias)), self.bias)
        self.u = float(setpoint_w)

    def parts(self) -> dict[str, float]:
        """(23-11-2026, Live chart) The set-point in the three parts that steer it together: ``sprong`` (what the last jump set, feed-forward), ``langzaam`` (the running sum, the integrating part) and
        ``fijn`` (the fine trimming and the PI steps since that jump: the rest). The three add up to the set-point. Only shown, nothing is steered by it."""
        if self.meter:  # (25-11-2026) on the meter only there is no jump: ``sprong`` is where the regulator started, ``fijn`` the P and D steps, ``langzaam`` the I steps since then
            return {"sprong": round(self.start_w, 1), "fijn": round(self.pd_sum, 1), "langzaam": round(self.u - self.start_w - self.pd_sum, 1)}
        return {"sprong": round(self.ff_part, 1), "fijn": round(self.u - self.ff_part - self.bias, 1), "langzaam": round(self.bias, 1)}

    def reset(self, setpoint_w: float = 0.0) -> None:
        self.u = float(setpoint_w)  # current set-point
        self.ff_part = float(setpoint_w)  # the part of the set-point the last jump set (see ``parts``)
        self.e1 = 0.0
        self.e2 = 0.0
        self.ef: float | None = None
        self.last_change: float | None = None
        self.last_t: float | None = None
        self.last_jump: float | None = None
        self.dip_since: float | None = None
        self.jump_dir: int = 0  # the sign of the error at the last jump (+1 charge more, -1 less)
        self.e_slow: float | None = None  # the error smoothed over a few seconds: only a lasting error reaches the running sum, meter noise averages out
        self.bias = 0.0  # the running sum of the error (W, + charge): what the learned ratio does not explain
        self._bias_sgn = 0
        self.fresh = True  # after a reset the first step starts from what the battery really does (the relative step below needs a true start)
        self.sent: float | None = None  # (step_meter) the set-point given out; ``u`` keeps counting below the threshold
        self.next_round: float | None = None  # (step_meter) the time of the next step
        self.start_w = float(setpoint_w)  # (step_meter) where the regulator started: with the sums of the P+D and the I steps it makes the set-point (``parts``)
        self.pd_sum = 0.0
        self.i_sum = 0.0
        self.meter = False  # the last step was a step on the meter only

    def _ramp(self, new: float, dt: float, p: NomParams) -> float:
        """Up is fast, down is damped: the set-point falls back toward rest by at most ``rate_w_s`` per second."""
        if p.rate_w_s <= 0:
            return new
        room = p.rate_w_s * min(max(dt, 1.0), 5.0)
        if self.u > 0 and new < self.u:
            return max(new, self.u - room)
        if self.u < 0 and new > self.u:
            return min(new, self.u + room)
        return new

    def step(self, now: float, grid_w: float, p: NomParams, max_charge_w: float, max_discharge_w: float, bat_w: float | None = None) -> NomResult:
        e = p.target_w - grid_w
        ed = min(max(p.err_damp, 0.0), 0.95)
        self.ef = e if self.ef is None else (1 - ed) * e + ed * self.ef
        lo, hi = -abs(max_discharge_w), abs(max_charge_w)
        self.u = min(max(self.u, lo), hi)  # limits may have changed
        dt = 0.0 if self.last_t is None else max(now - self.last_t, 0.0)
        self.last_t = now
        if bat_w is not None and self.fresh:
            self.fresh = False
            sgn = 1 if bat_w >= 0 else -1
            self.u = min(max(float(bat_w) / self._get_eta(sgn, float(bat_w)), lo), hi)  # the asked power that goes with what the battery gives now
            self.ff_part = self.u - self.bias
        if bat_w is not None:
            self._learn_eta(now, float(bat_w))
        self.e_slow = None if abs(e) > p.ff_w else (e if self.e_slow is None else 0.4 * e + 0.6 * self.e_slow)  # a big error (a jump) is not smoothed in: it would wind the sum up after the jump
        if abs(e) <= p.ff_w:
            self.dip_since = None
        if abs(e) <= p.hysteresis_w:
            self.e2, self.e1 = self.e1, self.ef
            return NomResult(round(self.u, 1), e, False, "hysterese")
        if bat_w is not None:  # feed-forward: the new set-point is what the battery does now plus the error, in one jump (a big error) or a part of it (a small one)
            if self.last_jump is not None and now - self.last_jump < p.settle_s:
                self.e_slow = None
                return NomResult(round(self.u, 1), e, False, "settle")
            sign = 1 if e > 0 else -1
            frac = p.reversal_frac if (self.jump_dir and sign != self.jump_dir and self.last_change is not None and now - self.last_change < p.reversal_s) else 1.0  # the grid swung to the other side after the last jump: overshoot, take only a part
            real = float(bat_w) + frac * e  # the real battery power that is needed
            sgn = 1 if real >= 0 else -1
            if sgn != self._bias_sgn or abs(self.u) < p.min_w:
                self.bias, self._bias_sgn = 0.0, sgn  # another direction, or the unit rests: the running sum starts again
            gain = 1.0 if abs(e) > p.ff_w else p.fine_gain
            bias_old = self.bias
            eta = self._get_eta(sgn, real)

            def ask() -> tuple[float, float, bool]:
                tg = real / eta + self.bias  # what has to be ASKED for it: a battery that gives 80 % of the ask is asked 25 % more (the lasting gap closes)
                cl = False
                if abs(real) > 0 and abs(tg - real) > ETA_MAX_INFLATE * abs(real):
                    tg = real + ETA_MAX_INFLATE * abs(real) * (1 if tg >= real else -1)  # safety clamp: never inflate more than 15% (Z never structurally imports from the grid)
                    cl = True
                rw = self.u + gain * (tg - self.u)  # relative to the set-point already given (22-11-2026): a battery that is still on its way to it does not make the set-point fall back (target = bat + error equals the set-point while the battery follows)
                return tg, rw, cl

            target, raw, clamped = ask()
            if dt > 0 and (gain != 1.0 or (abs(raw - self.u) < 1.0 and abs(e) <= 2 * p.ff_w)):  # the running sum: fine trimming, or a big error that no jump can move (the ratio is not learned yet)
                self.bias = min(max(self.bias + p.ki_fine * (e if self.e_slow is None else self.e_slow) * min(dt, 2.0), -abs(p.bias_max_w)), abs(p.bias_max_w))
                target, raw, clamped = ask()
                if clamped and (self.bias - bias_old) * (target - real) > 0:
                    self.bias = bias_old  # anti-windup: the clamp is reached, a bigger sum would change nothing
                    target, raw, clamped = ask()
            new = min(max(raw, lo), hi)
            if new != raw and ((new >= hi and e > 0) or (new <= lo and e < 0)):
                self.bias = bias_old  # anti-windup: at its power limit the sum does not grow
            if self.u >= p.min_w and e < 0 and new < 0.5 * self.u:  # a charging battery whose set-point would fall by more than half (toward rest): a dip of the sun
                self.dip_since = now if self.dip_since is None else self.dip_since
                if now - self.dip_since < p.dip_hold_s:
                    self.bias = bias_old  # held: nothing grows
                    return NomResult(round(self.u, 1), e, False, "dip")
            self.dip_since = None
            new = self._ramp(new, now - self.last_change if self.last_change is not None else dt, p)  # the fall-back budget counts from the last change: the pauses between changes are time too
            changed = abs(new - self.u) >= 1.0
            if changed and gain == 1.0:
                self.ff_part = new - self.bias  # a jump (feed-forward) sets this part; the fine steps after it are the rest
            if changed:
                if abs(new - self.u) > p.settle_min_w:  # only a real jump makes the battery wait; a fine trimming step is repeated at once
                    self.last_jump = now
                self.jump_dir = sign  # the overshoot damper looks at the last change, a fine step included
                self.last_change = now
            self.u = new
            self.ef, self.e1, self.e2 = None, 0.0, 0.0  # the PI starts fresh after a jump (no kick from the old error)
            return NomResult(round(self.u, 1), e, changed, "", changed)
        if self.last_change is not None and now - self.last_change < p.idle_s:
            return NomResult(round(self.u, 1), e, False, "idle")
        idle = max(p.idle_s, 1.0)
        du = p.kp * (self.ef - self.e1) + p.ki * self.ef * (min(dt, 10 * idle) / idle if dt else 1.0) + p.kd * (self.ef - 2 * self.e1 + self.e2)
        od = min(max(p.out_damp, 0.0), 0.95)
        new = min(max(self.u + du, lo), hi)
        new = (1 - od) * new + od * self.u
        new = self._ramp(new, dt, p)
        self.e2, self.e1 = self.e1, self.ef
        changed = abs(new - self.u) >= 1.0
        if changed:
            self.last_change = now
        self.u = new
        return NomResult(round(self.u, 1), e, changed)

    def begin(self, now: float, setpoint_w: float, ronde_s: float) -> None:
        """The regulation on the meter takes over from an order of the plan: it starts at this set-point and takes its first own step a round later."""
        self.reset(setpoint_w)
        self.meter, self.sent, self.last_t, self.next_round = True, self.u, now, now + max(float(ronde_s), 0.5)

    def step_meter(self, now: float, grid_w: float, p: NomParams, max_charge_w: float, max_discharge_w: float) -> NomResult:
        """The regulation on the METER ONLY, one step per round on the clock (``p.ronde_s``), whatever the age of the
        meter value (the battery power is never read here):

        * error = target - grid, damped (``err_damp``); with the raw error within ``hysteresis_w`` nothing changes;
        * step = Kp x (e - e1) + Ki x e + Kd x (e - 2 e1 + e2): velocity form, ``ki`` per ROUND (the profile scales it with the round, nomprofiel.py);
        * the output damped (``out_damp``) and held inside the power limits;
        * the threshold: a new set-point is given out only when it differs from the last one given out by more than ``drempel_w`` AND more than ``drempel_pct``
          of it; below it the regulator keeps counting (``u``) and what was given out stays.

        Between two rounds the call changes nothing (no state moves, so a call from the ten second tick or from a new meter reading does not add steps)."""
        self.meter = True
        lo, hi = -abs(max_discharge_w), abs(max_charge_w)
        if self.sent is None:
            self.sent = self.u
        e = p.target_w - grid_w
        rnd = max(float(p.ronde_s), 0.5)
        if self.next_round is not None and now < self.next_round - 0.3:  # one clock: a timer that lands a little early still counts (no skipped round)
            return NomResult(round(self.out, 1), e, False, "ronde")
        if p.niet_voor and now < min(p.niet_voor, (self.next_round if self.next_round is not None else now) + rnd):  # (1.2.1) a battery may not be written yet: step together with the write, else the regulator counts on while nothing happens
            return NomResult(round(self.out, 1), e, False, "ronde")
        self.next_round = now + rnd if (self.next_round is None or now - self.next_round > rnd) else self.next_round + rnd
        self.last_t = now
        ed = min(max(p.err_damp, 0.0), 0.95)
        self.ef = e if self.ef is None else (1 - ed) * e + ed * self.ef
        self.u = min(max(self.u, lo), hi)  # limits may have changed
        if abs(e) <= p.hysteresis_w:
            self.e2, self.e1 = self.e1, self.ef
            return NomResult(round(self.out, 1), e, False, "hysterese")
        dp = p.kp * (self.ef - self.e1) + p.kd * (self.ef - 2 * self.e1 + self.e2)
        di = p.ki * self.ef
        self.e2, self.e1 = self.e1, self.ef
        new = min(max(self.u + dp + di, lo), hi)
        od = min(max(p.out_damp, 0.0), 0.95)
        new = (1 - od) * new + od * self.u
        moved = new - self.u
        if abs(dp + di) > 1e-9:  # split what really moved over the P+D and the I part (for the Live chart only)
            self.pd_sum += moved * dp / (dp + di)
        self.u = new
        d = abs(self.u - self.sent)
        if d > p.drempel_w and d > p.drempel_pct * abs(self.sent):
            self.sent = self.u
            self.last_change = now
            return NomResult(round(self.sent, 1), e, True)
        return NomResult(round(self.sent, 1), e, False, "drempel")
