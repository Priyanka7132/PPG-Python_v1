<?php

exec("export LD_LIBRARY_PATH=/home/PPG-Python/ppg/C-Library/exec/:$LD_LIBRARY_PATH");
exec("./libPPG_V1.2S 16_PPGSrikanth_Input.csv /home/PPG-Python/ppg/C-Library/exec/ 16_PPGSrikanth 100 2 20 1", $out);
print_r($out);
?>
