# Onboard platinum reference calibration suppresses thermal drift in coastal buoy arrays

## Significance

Long-term ocean warming records depend on autonomous buoys that operate for months without manual servicing. Because underwater thermistors drift gradually across tidal heating cycles, uncalibrated buoys can introduce artificial temperature bias that distorts coastal baselines. Here, a compact onboard reference circuit calibrates each thermistor hourly against a sealed platinum coil, cutting temperature bias tenfold while adding minimal power draw. This hardware retrofit fits inside legacy waterproof enclosures, extending maintenance intervals and strengthening continuous shelf monitoring records.

## Abstract

Autonomous coastal buoy networks supply continuous temperature and salinity records across variable marine zones, yet gradual thermistor drift biases multi-season warming estimates. Fixed twelve-month sensor swaps limit that error, but routine vessel charters are expensive and interrupt time series during storm seasons. To stabilize readings in situ, we installed a sealed platinum reference resistor circuit inside eighteen coastal moorings spanning three estuaries and paired hourly differential comparisons with firmware zero-point resets. Across field deployments from spring through late autumn without manual visits, onboard reference calibration lowered temperature bias from 0.4 degrees to 0.04 degrees. Over twelve continuous months of operation, hourly checks added less than two percent to annual battery demand per buoy, and the calibration board fit inside legacy waterproof enclosures without modifying external seals. Reducing drift tenfold while preserving multi-year power margins allowed field programs to cut scheduled vessel maintenance trips in half during the second deployment year.

## Results

Uncalibrated thermistors drifted upward by 0.4 degrees across estuarine field deployments. Prior benchtop calibration curves under constant laboratory temperatures missed rapid tidal heating cycles in shallow coastal waters, allowing cumulative electronic bias to build over extended sampling intervals [@chen2022buoy].

Integrating a sealed platinum reference coil inside each buoy housing halted that upward temperature bias. Across all eighteen coastal buoy moorings spanning three estuaries, hourly coil comparisons held residual temperature error at 0.04 degrees from spring through late autumn without manual servicing. Pairing those hourly temperature checks with firmware zero-point resets further stabilized winter buoy readings [@ramirez2024firmware].

Power overhead stayed low. Continuous hourly self-calibration increased total annual battery demand by less than two percent over twelve continuous months, maintaining multi-year power stability under winter conditions. Because the compact calibration board installed directly inside legacy waterproof enclosures without seal modifications, coastal monitoring teams halved scheduled vessel maintenance visits during the second year of deployment.
