# Vehicle Fleet Maintenance Advisor – Test Log

## Test Cases

| Test No. | Test Description | Expected Result | Actual Result | Status |
|---|---|---|---|---|
| 1 | Upload valid CSV with 122 records | Records should load successfully | To be tested | Not tested |
| 2 | Upload empty CSV file | Application should show an error | To be tested | Not tested |
| 3 | Upload CSV with missing columns | Application should display missing column names | Missing columns detected correctly | PASS |
| 4 | Vehicle travelled 10,000 km or more since service | Vehicle should be marked as due | To be tested | Not tested |
| 5 | Vehicle service date is 180 days or older | Vehicle should be marked as due | To be tested | Not tested |
| 6 | Vehicle is below both maintenance limits | Vehicle should not be marked as due | To be tested | Not tested |
| 7 | Current odometer is lower than last service odometer | Record should be flagged as invalid | To be tested | Not tested |
| 8 | Maintenance cost is negative | Record should be flagged as invalid | To be tested | Not tested |
| 9 | Vehicle has no service history | Application should identify missing history and avoid making an unsupported maintenance decision | To be tested | Not tested |
| 10 | Generate AI weekly maintenance schedule | Scheduled vehicle IDs must exactly match the due list | To be tested | Not tested |

## Testing Summary

- Total test cases: 10
- Passed: 0
- Failed: 0
- Not tested: 10

## Prompt Improvement

Original prompt: Explain why this vehicle is due for maintenance.

Improved prompt: Explain why this vehicle is due for maintenance using its service distance and days since last service. Use simple English. Do not diagnose mechanical faults. Give only a maintenance recommendation.

Retest the AI maintenance note after changing the prompt and record the result.

