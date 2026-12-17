# EnergyGridExporter

A mod for Satisfactory that serves the state of the power grid on port 12345.

| Address | Content |
|---|---|
| `GET /power` | circuits |
| `GET /buildings` | buildings |
| `GET /both` | both |
| `ws://localhost:12345/ws/both` | both, once per second |

**The server has no authentication and listens on all network interfaces.** Anyone who can
reach the computer on this port can read the data. Block the port with a firewall outside a trusted network.

## Build

Needs the Satisfactory Mod Loader (SML 3.12 or newer) and the modding toolchain described at
<https://docs.ficsit.app>. Copy `EnergyGridExporter/` into the `Mods/` folder of the modding project,
build the project and package the mod with Alpakit. The mod has no icon file of its own.

## Third-party code

`Source/ThirdParty/httplib/include/httplib.h` is [cpp-httplib](https://github.com/yhirose/cpp-httplib),
copyright Yuji Hirose, MIT License. Its notice is at the top of the file.
