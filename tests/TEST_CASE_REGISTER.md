# RouteRanker — Delhi Testing Register

**Testing date:** 3 December 2026
**Scope:** Delhi DTC + DIMTS only
**Test approach:** pytest unit tests and Streamlit AppTest dashboard checks

## Test cases

| Test Case ID | Module | Test Scenario | Test Steps | Test Data | Expected Result | Actual Result | Status | Remarks |
|---|---|---|---|---|---|---|---|---|
| RR-001 | Feature engineering | GTFS loading, ID cleaning, time/date parsing and service-date construction | Run `python -m pytest .\tests\test_feature_engineering.py -v` | Valid and invalid GTFS values, times and dates | Valid inputs are processed; invalid values and exceptional cases are handled | 18 tests passed; 2 pandas deprecation warnings | PASS | Warnings are not test failures; review deprecated weekday API separately |
| RR-002 | Data validation | Stop-time validation, rollover, malformed times, duplicate trip-sequence and missing columns | Run `python -m pytest .\tests\test_validate_stop_times.py -v` | Valid, malformed and duplicate stop-time records | Valid times are interpreted correctly; invalid records are identified without import-time data scans | 15 tests passed | PASS | Validation scan is invoked through the script entry point |
| RR-003 | Preprocessing | Dataset splitting, leakage exclusions, missing/infinite values and invalid route IDs | Run `python -m pytest .\tests\test_preprocess_data.py -v` | Valid and invalid preprocessing inputs | Preprocessing produces valid splits and handles invalid inputs; excluded features do not leak | 9 tests passed | PASS | Tests exercise the preprocessing function, not the old multi-city main workflow |
| RR-004 | Passenger model artifacts | Verify saved model metadata, holdout predictions, keys and evaluation metrics | Run `python -m pytest .\tests\test_delhi_model_artifacts.py -v` | Saved Delhi model outputs | Artifacts match the documented October 2026 holdout, have valid keys and nonnegative predictions | 8 tests passed | PASS | Read-only artifact checks; no model retraining |
| RR-005 | New-route prediction | Feature preparation, reconstruction and invalid-input paths | Run `python -m pytest .\tests\test_new_route_prediction.py -v` | Valid feature inputs and negative-path cases | Feature preparation works and invalid inputs are rejected or handled | 12 tests passed | PASS | Does not claim successful real-world deployment or unseen-route generalization |
| RR-006 | Dashboard navigation | Load all seven dashboard pages | Use Streamlit AppTest and select each navigation page | Overview, Route Explorer, Ticketing Analytics, Passenger Models, Route Intelligence, Optimization Review, Data & Methodology | Each page loads without application exceptions | All seven pages loaded with zero exceptions | PASS | Bare-mode missing ScriptRunContext warning is expected in AppTest |
| RR-007 | Route Explorer | Filter route inventory by agency | Select All agencies, DIMTS and DTC | Delhi route inventory | Named agency selections show only matching agency routes | All agencies: 2,403 rows; DIMTS: 396; DTC: 573; zero exceptions | PASS | 1,434 routes have missing agency names and remain in All agencies |
| RR-008 | Ticketing Analytics | Filter ticket observations by agency | Select DIMTS and DTC in the page-specific agency filter | October 2026 mapped ticketing observations | Results and agency summaries reflect the selected agency | DIMTS: 2,070 relative-screening rows; DTC: 4,515; zero exceptions | PASS | Relative-screening total: 6,585 rows |
| RR-009 | Ticketing Analytics | Filter by route ID | Enter `5737` in Route ID contains | Route ID 5737 | Displayed route-level results match the search | Returned tables contained matching route 5737 rows; zero exceptions | PASS | Search interaction verified |
| RR-010 | Ticketing Analytics | Search for a route with no match | Enter `NO_SUCH_ROUTE` | Nonexistent route identifier | Dashboard displays its empty-result message without crashing | No result tables rendered; zero exceptions | PASS | Expected negative-path handling, not a defect |
| RR-011 | Ticketing Analytics | Filter by date | Compare full October with 1 October only | October 2026; 1 October 2026 | Aggregated results change to reflect the selected date range | Agency-summary recorded passengers changed from 1,123,642 to 40,850; zero exceptions | PASS | Confirms date filter affects ticketing calculations |
| RR-012 | Passenger Models | Select route and prediction column | Select route 5737; switch between Random Forest and XGBoost | Saved holdout prediction data | Route selection filters rows and prediction-column selection changes displayed predictions | Route 5737 returned 129 rows; prediction values changed between models; zero exceptions | PASS | Global Agency selector is documented for route-inventory pages, not Passenger Models |
| RR-013 | Passenger Models | Compare model evaluation metrics | Open Passenger Models and inspect full evaluation table | 45,064 full-holdout observations | Dashboard metrics agree with saved evaluation results | Calendar baseline MAE 2.336639, RMSE 3.982883, R² 0.797553; all four model rows matched saved results | PASS | Only 9 unseen-route test observations; insufficient for generalization claims |
| RR-014 | Route Intelligence | Change KMeans feature configuration | Select `without_duration_5_features` | Available KMeans configurations | Metrics, profiles and assignments update to the selected configuration | Tables updated to selected configuration; zero exceptions | PASS | Configuration label `baseline_6_features` lists only five feature names in available metadata; report recorded features accurately |
| RR-015 | Route Intelligence | Search schedule-intensity classification | Enter `5737` in Search route classification | Route ID 5737 | Classification result contains the matching route | Exactly one matching classification row; zero exceptions | PASS | Classification is schedule-derived, not passenger-demand classification |
| RR-016 | Route Intelligence | Search cluster assignment | Enter `5737` in Search assigned route ID | Route ID 5737 | Cluster lookup contains the matching assignment | Exactly one matching assignment row; zero exceptions | PASS | Cluster search does not filter the separate classification table |
| RR-017 | Optimization Review | Filter candidate shortlist by agency | Select DTC in global Agency selector | Delhi candidate shortlist | Candidate table contains only selected-agency candidates | DTC shortlist contained 49 rows, all DTC; zero exceptions | PASS | Simulation table is independent of this agency filter |
| RR-018 | Optimization Review | Check one-extra-trip scenario calculations | Inspect simulation statuses, gap reductions and medians | 200 candidate patterns | Eligible patterns receive a hypothetical calculation; one-departure patterns are excluded | 169 eligible; 31 excluded; 155 reduced gaps; 14 unchanged; none increased; median maximum gap 280 to 175 minutes | PASS | Hypothetical schedule calculation only; no operational change implemented |
| RR-019 | Data & Methodology | Render source-file inventory table | Open Data & Methodology | Loaded dashboard data and metadata | Inventory renders without mixed-type serialization errors | After converting mixed numeric/text display columns to strings, page rendered with zero exceptions and no Arrow warning | PASS | Earlier serialization issue fixed and retested |

## Combined unit-test result

**Final rerun date:** 3 December 2026

Command:

`python -m pytest .\tests -v`

**Result:** 62 passed, 0 failed, 2 warnings in 3.09 seconds.

Both warnings are pandas deprecation warnings at `feature_engineering.py:152`: `Series.dt.weekday` is deprecated; pandas recommends `Series.dt.day_of_week`. They did not affect test results.

## Defect and failure-scenario record

### DEF-001 — mixed-type Data & Methodology table

- **Module:** Dashboard — Data & Methodology
- **Scenario:** Display missing metadata using an em dash in columns that otherwise contain numeric values.
- **Reproduction:** Open Data & Methodology using Streamlit AppTest.
- **Observed issue:** PyArrow raised an `ArrowInvalid` conversion warning because a column mixed numeric values with text.
- **Expected result:** The source-file inventory should render without a serialization warning.
- **Correction:** Convert the displayed `Rows loaded` and `Size (KB)` values to strings and use `N/A` for unavailable values.
- **Retest:** Page rendered with zero exceptions and no Arrow serialization warning.
- **Status:** Fixed and retested.
- **Screenshot:** Not captured in the current test session.

### FS-001 — nonexistent route search

- **Module:** Ticketing Analytics
- **Scenario:** Search for `NO_SUCH_ROUTE`.
- **Reproduction:** Enter the identifier in Route ID contains.
- **Expected result:** Show the no-matching-observations message without crashing.
- **Actual result:** No result tables rendered and AppTest reported zero exceptions.
- **Status:** Handled as expected; not a confirmed defect.
- **Screenshot:** Not captured in the current test session.

### FS-002 — malformed stop-time input

- **Module:** Stop-time validation
- **Scenario:** Supply malformed time values to the validation logic.
- **Reproduction:** Run `python -m pytest .\tests\test_validate_stop_times.py -v`.
- **Expected result:** Malformed values are identified or handled by the validation logic rather than silently treated as valid times.
- **Actual result:** The stop-time validation test suite passed, including malformed-time cases.
- **Status:** Handled as expected; not a confirmed defect.
- **Screenshot:** Not captured in the current test session.

## Testing limitations

- AppTest verifies dashboard rendering and tested interactions; it does not replace full browser-based manual testing.
- No Postman/API tests were performed because this testing work did not establish an API endpoint.
- No live bus operations or timetable changes were tested.
- The one-extra-trip scenario is hypothetical, not proof of operational feasibility.
- No screenshots were captured during these automated checks. Capture screenshots of the running dashboard and any reproducible issue before the mentor demonstration.
