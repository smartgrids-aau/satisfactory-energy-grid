# Main dataset

`satisfactory_energy_grid.sqlite.gz`: one play session in one factory with a single circuit.
Unpack with `gunzip -k satisfactory_energy_grid.sqlite.gz`.

19,641 samples at about one per second, about 5.5 hours. The factory has 56 buildings of seven types.

| Table | Rows | Content |
|---|---:|---|
| `building_types` | 7 | type names |
| `recipes` | 14 | base power per type and recipe |
| `buildings` | 63 | type, recipe, overclock, production multiplier, in-game id. 56 buildings: the Converter and the Particle Accelerators have several rows, because the logger derives their base power from a varying value |
| `building_measurements` | 1,099,896 | `timestamp` (Unix time), `building`, `power_consumption` (MW) |
| `power_measurements` | 19,641 | `timestamp`, circuit ids, `power_consumption` and `max_power_consumption` (MW) |
