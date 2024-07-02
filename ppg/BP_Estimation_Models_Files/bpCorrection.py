# -*- coding: utf-8 -*-
##%% Copyright (c) iMedrix  - All Rights Reserved
##%
##% Program Name: bpCorrection
##% Product Version Details: 1.0
##% Description: BP correction function
##%
##% NOTICE: All information contained herein is, and remains the property of iMedrix
##%         The intellectual and technical concepts contained herein are proprietary to iMedrix
##%         are protected by copyright law. Dissemination of this information or reproduction of this material
##%         is strictly forbidden unless prior written permission is obtained from iMedrix Systems.
##%
##% Author: Niranjan - DSP Team
##% Latest Update:


def correctBP(eSBP,eDBP,rSBP,rDBP,pr,g):
    
    # eSBP - Estimated SBP
    # eDBP - Estimated DBP
    # rSBP - Reference SBP
    # rDBP - Reference DBP
    # pr = Pulse Rate
    # g - Gender (M | F)
    
    # Outputs
    # cSBP - Corrected SBP
    # cDBP - Corrected DBP
    
    dSBP = rSBP - eSBP;
    dDBP = rDBP - eDBP;
    if (g == 'M'):
        cSBP = round((eSBP+(0.08)*pr) + (0.75*dSBP));
        cDBP = round((eDBP+(0.04)*pr) + (0.75*dDBP));
    elif (g == 'F'):
        cSBP = round((eSBP+(0.04)*pr) + (0.75*dSBP));
        cDBP = round((eDBP+(0.025)*pr) + (0.75*dDBP));
    else:
        cSBP = round((eSBP+(0.06)*pr) + (0.75*dSBP));
        cDBP = round((eDBP+(0.06)*pr) + (0.75*dDBP));

    if (cSBP >= (rSBP+25)):
        cSBP = rSBP;
    if (cDBP >= (rDBP+25)):
        cDBP = rDBP;

    return cSBP,cDBP;      
