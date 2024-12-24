<?php

// exec("export LD_LIBRARY_PATH=/home/PPG-Python/ppg/C-Library/exec/:$LD_LIBRARY_PATH");
exec("./libPPG_V1.2.2.1S 16_PPGSrikanth_Input.csv /home/PPG-Python/ppg/C-Library/exec/ 16_PPGSrikanth_Input 100 2 20 1 0", $out);
exec("./libPPG_V1.2.2.1S Normalized_mimicdb_041_041_40s_125Fs.csv /home/PPG-Python/ppg/C-Library/exec/ Normalized_mimicdb_041_041_40s_125Fs 125 2 40 1 1", $out);
print_r($out);
?>
