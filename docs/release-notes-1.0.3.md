<!-- Release title: v1.0.3 — The Next Day -->

## 🏠🧭 One layout. Every project. Welcome to SatScan's home.

**Batterijplan Pro · v1.0.3 · release**

> ### 🔌 Your battery, your route: Pro steers it
> Pro now steers every battery whose integration has control entities, and a Marstek from V3 needs no extra hardware any more.

| 🔌 **Modbus TCP/IP** | A Marstek from V3 is steered over the network, without extra hardware. |
|---|---|
| 🔋 **More brands steered** | Every integration that can set a power, now also Sigenergy and Victron, three phases too. |
| 📏 **Finds your values** | Capacity and released charge and discharge power come from the integration. |
| ✅ **Your confirmation** | Pro still steers a battery only after you have confirmed it. |
| 🤝 **Calmer take-over check** | Pro no longer stops because of its own command or an old value. |
| 🧹 **No phantom battery** | One battery is one battery, and there is no empty second one. |

### ⚠️ Good to know
- **Confirm again:** a battery that Pro could only read before asks for your confirmation once more.
- **Anker SOLIX:** Pro's own Modbus connection is gone. Use the **official Anker SOLIX integration**.
- **Control entities off:** some integrations switch them off; Pro names the ones to switch on.

### 🔌 Three routes to a Marstek
- **Modbus TCP/IP** (from V3, without extra hardware).
- An **ESP32 board** (ESPHome, RS485).
- **MQTT**.

### 📏 Your values
- Capacity, maximum charge and maximum discharge are read from the integration.
- The released power counts, for example 800 or 2500 W.
- When the integration gives nothing, the factory value of the model is used.

### 🔋 What stays read only
- A battery your supplier steers.
- A battery whose integration cannot set a power.

### ✨ Small things that make a difference
- With Sigenergy the integration must not be set to read only.
- The screen Meters shows the hour with the right abbreviation in English and German.
- All changes are in the [CHANGELOG](../CHANGELOG.md).

### 🔧 Fixes
- Pro stopped steering while nothing else controlled the battery.
- A second battery showed up with one battery, with a warning.
- The same battery through two integrations counted twice.
- Not every found battery had a remove button.

### ⬆ Updating
1. Update Batterijplan Pro in the Marketplace and restart Home Assistant.
2. Confirm your batteries under Battery profiles when Pro asks.
3. Steering a Marstek over Modbus TCP/IP: switch on the control entities that Pro names.

*Facts, only facts matter.* 🔋
