<?php
// V1.2.3 - Niranjan R - 21-Feb-2025
exec("./libPPG_V1.2.3S ./test_data/BA3043_144_26-Nov-2024_12_37_PM_14_10s_100Hz.csv ./test_result/ BA3043_144_26-Nov-2024_12_37_PM_14_10s_100Hz.csv 100 2 10 1 0 1", $out);
exec("./libPPG_V1.2.3S ./test_data/Normalized_mimicdb_041_041_15s_500Fs.csv ./test_result/ Normalized_mimicdb_041_041_15s_500Fs.csv 500 2 15 1 0 1", $out);
exec("./libPPG_V1.2.3S ./test_data/Normalized_mimicdb_041_041_20s_500Fs.csv ./test_result/ Normalized_mimicdb_041_041_20s_500Fs.csv 500 2 20 1 0 1", $out);
exec("./libPPG_V1.2.3S ./test_data/Normalized_mimicdb_041_041_30s_125Fs.csv ./test_result/ Normalized_mimicdb_041_041_30s_125Fs.csv 125 2 30 1 0 1", $out);
exec("./libPPG_V1.2.3S ./test_data/Normalized_mimicdb_041_041_40s_125Fs.csv ./test_result/ Normalized_mimicdb_041_041_40s_125Fs.csv 125 2 40 1 0 1", $out);
exec("./libPPG_V1.2.3S ./test_data/Normalized_mimicdb_041_041_50s_125Fs.csv ./test_result/ Normalized_mimicdb_041_041_50s_125Fs.csv 125 2 50 1 0 1", $out);
exec("./libPPG_V1.2.3S ./test_data/Normalized_mimicdb_041_041_60s_125Fs.csv ./test_result/ Normalized_mimicdb_041_041_60s_125Fs.csv 125 2 60 1 0 1", $out);
print_r($out);
?>
