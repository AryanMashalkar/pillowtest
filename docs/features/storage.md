# Storage

- STO-01 Migrations: the SQLite schema is versioned and upgraded on start.
- STO-02 Homes and rooms: create, rename, mark as bedroom and delete.
- STO-03 Owner separation: data is scoped to a hashed client key.
- STO-04 History: measurements per room in time order, each removable; no audio is kept.
- STO-05 Door comparison: latest door-open level against latest door-closed level, with a wider band after recalibration.
- STO-06 Trend: flags a level drop between comparable readings.
- STO-07 Room ranking: bedrooms needing attention come first, judged by the worse of open and closed door.
- STO-08 Retest reminders: rooms never tested or not tested within a chosen interval.
- STO-09 Data export: everything held for one owner as one document.
- STO-10 Delete my data: removes homes, rooms, measurements and devices, overwriting the rows.
- STO-11 Name checks: empty, overlong, unprintable and duplicate names are refused.
- STO-12 Atomic requests: a failed request leaves no partial data behind.
