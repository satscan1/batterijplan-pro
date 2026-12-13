"""An own small Modbus TCP client and the link with an Anker SOLIX battery .

The register map is the one the user delivered (``profielen.ANKER_MODBUS``) and is NOT tested on hardware. What the delivery does not say, this module derives and marks as such:
the width of the registers (the power registers 10002, 10008, 10010, 10012 and the counters 10262, 10264 lie two apart: 32 bits; the charge level 10014: 16 bits) and the order of the two
words of a 32-bit value (high word first). The first real trial must confirm these (doc 12).

Rules from the delivery: only ONE Modbus connection at a time (a refused or broken connection is reported as "busy", never forced); poll quietly (every 10 s, never faster than 5 s); to steer, 10064 = 3,
then 10071 (INT32): charging = -P, discharging = +P, stop = 0; on a time-out write 0 to 10071 and after 30 s set 10064 back to 0 (the battery regulates itself again).
The power the battery reports (10008) has the opposite sign: plus is discharging. ``poll`` hands it over as it is; the unit says so (``power_sign`` = -1) and the reading turns it round.
"""
from __future__ import annotations

import asyncio
import logging
import struct
from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import profielen
except ImportError:  # pragma: no cover
    import profielen  # type: ignore[no-redef]

_LOGGER = logging.getLogger(__name__)
READ_HOLDING, WRITE_SINGLE, WRITE_MULTIPLE = 0x03, 0x06, 0x10


class ModbusError(Exception):
    """The connection or the answer is wrong."""


class ModbusBusy(ModbusError):
    """The connection is refused or broken at once: another program probably uses the one Modbus connection the battery allows."""


class ModbusTimeout(ModbusError):
    """No answer in time."""


def words_to_int32(hi: int, lo: int) -> int:
    v = ((hi & 0xFFFF) << 16) | (lo & 0xFFFF)
    return v - (1 << 32) if v & 0x80000000 else v


def words_to_uint32(hi: int, lo: int) -> int:
    return ((hi & 0xFFFF) << 16) | (lo & 0xFFFF)


def int32_to_words(v: int) -> list[int]:
    v &= 0xFFFFFFFF
    return [(v >> 16) & 0xFFFF, v & 0xFFFF]


class Client:
    """One connection, one request at a time."""

    def __init__(self, host: str, port: int = 502, unit: int = 1, timeout: float = 3.0) -> None:
        self.host, self.port, self.unit, self.timeout = host, int(port), int(unit), float(timeout)
        self._r: asyncio.StreamReader | None = None
        self._w: asyncio.StreamWriter | None = None
        self._tid = 0
        self._lock = asyncio.Lock()

    @property
    def connected(self) -> bool:
        return self._w is not None and not self._w.is_closing()

    async def connect(self) -> None:
        if self.connected:
            return
        try:
            self._r, self._w = await asyncio.wait_for(asyncio.open_connection(self.host, self.port), self.timeout)
        except asyncio.TimeoutError as err:
            raise ModbusTimeout("connect") from err
        except OSError as err:  # refused, reset, unreachable
            raise ModbusBusy(f"connect: {err.__class__.__name__}") from err

    async def close(self) -> None:
        w, self._r, self._w = self._w, None, None
        if w is not None:
            try:
                w.close()
                await asyncio.wait_for(w.wait_closed(), 1.0)
            except (OSError, asyncio.TimeoutError):
                pass

    async def _request(self, pdu: bytes) -> bytes:
        async with self._lock:
            await self.connect()
            assert self._r is not None and self._w is not None
            self._tid = (self._tid + 1) & 0xFFFF
            frame = struct.pack(">HHHB", self._tid, 0, len(pdu) + 1, self.unit) + pdu
            try:
                self._w.write(frame)
                await asyncio.wait_for(self._w.drain(), self.timeout)
                head = await asyncio.wait_for(self._r.readexactly(7), self.timeout)
                tid, proto, length, _unit = struct.unpack(">HHHB", head)
                body = await asyncio.wait_for(self._r.readexactly(length - 1), self.timeout)
            except asyncio.TimeoutError as err:
                await self.close()
                raise ModbusTimeout("no answer") from err
            except (asyncio.IncompleteReadError, ConnectionError, OSError) as err:
                await self.close()
                raise ModbusBusy(f"connection broken: {err.__class__.__name__}") from err
            if tid != self._tid or proto != 0 or not body:
                await self.close()
                raise ModbusError("wrong answer")
            if body[0] == pdu[0] | 0x80:
                raise ModbusError(f"exception code {body[1] if len(body) > 1 else '?'}")
            if body[0] != pdu[0]:
                raise ModbusError("wrong function")
            return body

    async def read_holding(self, address: int, count: int) -> list[int]:
        body = await self._request(struct.pack(">BHH", READ_HOLDING, address, count))
        n = body[1]
        if n != count * 2 or len(body) < 2 + n:
            raise ModbusError("short answer")
        return list(struct.unpack(f">{count}H", body[2:2 + n]))

    @staticmethod
    def _may_write() -> None:
        if not profielen.MODBUS_SCHRIJVEN_AAN:  # the one gate of every write: before a connection is made or a byte is sent
            raise ModbusError("writing over Modbus is off: not tested on real hardware")

    async def write_single(self, address: int, value: int) -> None:
        self._may_write()
        await self._request(struct.pack(">BHH", WRITE_SINGLE, address, value & 0xFFFF))

    async def write_multiple(self, address: int, values: list[int]) -> None:
        self._may_write()
        pdu = struct.pack(">BHHB", WRITE_MULTIPLE, address, len(values), len(values) * 2) + struct.pack(f">{len(values)}H", *[v & 0xFFFF for v in values])
        await self._request(pdu)


class Fallback:
    """What to do when the battery stops answering while Pro steers it: at once write 0 to the power register, and 30 s after the first failure set the control register back to self-consumption.
    Pure state: ``fail`` and ``succeed`` tell what happened, ``step`` tells what is due now."""

    def __init__(self, back_after_s: float = 30.0) -> None:
        self.back_after_s = back_after_s
        self.since: float | None = None
        self.zero_done = False
        self.back_done = False

    def fail(self, now: float) -> None:
        if self.since is None:
            self.since, self.zero_done, self.back_done = now, False, False

    def succeed(self) -> None:
        self.since, self.zero_done, self.back_done = None, False, False

    def step(self, now: float) -> list[str]:
        if self.since is None:
            return []
        due: list[str] = []
        if not self.zero_done:
            due.append("zero")
        if not self.back_done and now - self.since >= self.back_after_s:
            due.append("selfuse")
        return due

    def done(self, what: str) -> None:
        if what == "zero":
            self.zero_done = True
        elif what == "selfuse":
            self.back_done = True


class AnkerLink:
    """The link with one Anker SOLIX battery over its own Modbus connection."""

    def __init__(self, client: Client, regs: dict[str, Any], clock: Any = None) -> None:
        self.c, self.m = client, regs
        self.ctl_on = False  # Pro has set 10064 to 3
        self.fb = Fallback(float(regs.get("terug_naar_zelfverbruik_s", 30.0)))
        self.status = "uit"  # uit | ok | bezet | geen_antwoord | fout
        self.detail = ""
        self.values: dict[str, float] = {}

    async def _u16(self, key: str) -> int:
        return (await self.c.read_holding(int(self.m[key]), 1))[0]

    async def _i32(self, key: str) -> int:
        hi, lo = await self.c.read_holding(int(self.m[key]), 2)
        return words_to_int32(hi, lo)

    async def _u32(self, key: str) -> int:
        hi, lo = await self.c.read_holding(int(self.m[key]), 2)
        return words_to_uint32(hi, lo)

    async def poll(self, now: float) -> dict[str, float]:
        """One reading: charge level (%), battery power as the battery reports it (W, plus = discharging), house, grid and solar power (W) and the two counters (kWh). Reports the state of the connection."""
        try:
            out = {"soc": float(await self._u16("soc")), "power_raw": float(await self._i32("batterijvermogen")), "house_w": float(await self._i32("huis")),
                   "grid_w": float(await self._i32("net")), "solar_w": float(await self._i32("zon")),
                   "energy_in_kwh": await self._u32("teller_laden") * float(self.m["teller_factor_kwh"]), "energy_out_kwh": await self._u32("teller_ontladen") * float(self.m["teller_factor_kwh"])}
        except ModbusBusy as err:
            self._failed(now, "bezet", str(err))
            raise
        except ModbusTimeout as err:
            self._failed(now, "geen_antwoord", str(err))
            raise
        except ModbusError as err:
            self._failed(now, "fout", str(err))
            raise
        self.status, self.detail = "ok", ""
        self.fb.succeed()
        self.values = out
        return out

    def _failed(self, now: float, status: str, detail: str) -> None:
        self.status, self.detail = status, detail
        if self.ctl_on:
            self.fb.fail(now)

    async def set_power(self, action: str, power_w: float) -> None:
        """Steer: control on (10064 = 3) once, then the power register: charging = -P, discharging = +P, stop = 0."""
        if not self.ctl_on:
            await self.c.write_single(int(self.m["besturing"]), int(self.m["besturing_aan"]))
            self.ctl_on = True
        v = 0 if action == "stop" else (-int(round(power_w)) if action == "charge" else int(round(power_w)))
        await self.c.write_multiple(int(self.m["vermogen_schrijven"]), int32_to_words(v))

    async def release(self) -> None:
        """Hand the battery back: power 0, then control off (10064 = 0)."""
        await self.c.write_multiple(int(self.m["vermogen_schrijven"]), int32_to_words(0))
        await self.c.write_single(int(self.m["besturing"]), int(self.m["besturing_uit"]))
        self.ctl_on = False
        self.fb.succeed()

    async def fallback(self, now: float) -> list[str]:
        """Carry out what the fallback says is due (a failed write is tried again at the next step). Returns what was done."""
        done: list[str] = []
        for what in self.fb.step(now):
            try:
                if what == "zero":
                    await self.c.write_multiple(int(self.m["vermogen_schrijven"]), int32_to_words(0))
                else:
                    await self.c.write_single(int(self.m["besturing"]), int(self.m["besturing_uit"]))
                    self.ctl_on = False
                self.fb.done(what)
                done.append(what)
            except ModbusError:
                break  # not reachable: try again at the next step
        return done

    def view(self) -> dict[str, Any]:
        return {"status": self.status, "detail": self.detail, "besturing_aan": self.ctl_on, "terugval": self.fb.since is not None}
