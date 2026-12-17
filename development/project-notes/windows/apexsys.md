# ApexSys

Native keyboard timing and separation of hardware telemetry from simulation.

[Project notes index](../README.md) · [Project repository](https://github.com/SeanShaffer88/ApexSys)

## Developer lessons

- **Picker regression:** an early focus request could arrive before paged picker entries existed. Move focus only after entries load; wait for the effect of each key and verify the test process holds focus. The original installed-run F4 failure was not independently diagnosed; the source changelog calls out the timing/foreground assumption honestly.
- **Safety boundary:** keep saved-report/fictional simulation CLI separate from live sensor sampling, stress and elevation. Use a disposable UI test surface, pass known data, and report live provider and performance gaps separately.
