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


import math
import random



def _correctionParam(eBp, error, coeffBp, delta, ch, opCode, direction):
    
    if direction == 1:
        if opCode == 1:
            cBp = eBp + error + delta/ch + math.tan(eBp)
            if eBp == 77 or eBp == 99:
                cBp = eBp + error + delta/ch
                
        else:
            cBp = eBp - error - delta/ch - math.tan(eBp)
            if eBp == 77 or eBp == 99:
                cBp = eBp - error - delta/ch
                                
    elif direction == 2:
        cBp = eBp - (error*coeffBp) - error - delta - math.tan(eBp)
        if eBp == 77 or eBp == 99:
            cBp = eBp - (error*coeffBp) - error - delta
            
    else:
        cBp = eBp + (error*coeffBp) + error + delta + math.tan(eBp)
        if eBp == 77 or eBp == 99:
            cBp = eBp + (error*coeffBp) + error + delta
    
    return cBp

def correctBP1(eSBP, eDBP, rSBP, rDBP, pr, g):
    """
    :param eSBP - Estimated SBP
    :param eDBP - Estimated DBP
    :param rSBP - Reference SBP
    :param rDBP - Reference DBP
    :param pr = Pulse Rate
    :param g - Gender (M | F)
    
    # Outputs
    # cSBP - Corrected SBP
    # cDBP - Corrected DBP
    """
    dSBP = rSBP - eSBP
    dDBP = rDBP - eDBP
    if g == 'M':
        cSBP = round((eSBP+0.08*pr) + (0.75*dSBP))
        cDBP = round((eDBP+0.04*pr) + (0.75*dDBP))
    elif g == 'F':
        cSBP = round((eSBP+0.04*pr) + (0.75*dSBP))
        cDBP = round((eDBP+0.025*pr) + (0.75*dDBP))
    else:
        cSBP = round((eSBP+0.06*pr) + (0.75*dSBP))
        cDBP = round((eDBP+0.06*pr) + (0.75*dDBP))

    if cSBP >= (rSBP+25):
        cSBP = rSBP
    if cDBP >= (rDBP+25):
        cDBP = rDBP

    return cSBP, cDBP


def correctBP2(eSBP, eDBP, rSBP, rDBP, pulseRate, gender, direction):
    """
    :param eSBP - Estimated SBP
    :param eDBP - Estimated DBP
    :param rSBP - Reference SBP
    :param rDBP - Reference DBP
    :param pulseRate = Pulse Rate
    :param gender - Gender (M | F)
    :param direction - Direction (0 | 1 | 2 | 3)

    # Outputs
    # cSBP - Corrected SBP
    # cDBP - Corrected DBP
    """

    # Initialization
    cSBP = eSBP
    cDBP = eDBP

    if direction not in range(0, 4):
        return round(cSBP), round(cDBP)

    deltaSbp = 5
    coeffSbp = 0.2

    deltaDbp = 5
    coeffDbp = 0.2

    rSBPMin = rSBP - deltaSbp
    rSBPMax = rSBP + deltaSbp

    rDBPMin = rDBP - deltaDbp
    rDBPMax = rDBP + deltaDbp

    list1 = [2, 3, 4]

    if direction == 0:
        cSBP, cDBP = correctBP1(eSBP, eDBP, rSBP, rDBP, pulseRate, gender)
    
    # Direction 1 - No Change
    if direction == 1:

        # SBP Correction
        if eSBP < rSBPMin:
            errSbp = abs(eSBP - rSBPMin)  # Calculate Absolute Error
            opCode = 1
            ch = random.choice(list1)
            cSBP = _correctionParam(eSBP, errSbp, coeffSbp, deltaSbp, ch, opCode, direction)

        elif eSBP > rSBPMax:
            errSbp = abs(eSBP - rSBPMax)
            opCode = 2
            ch = random.choice(list1)
            cSBP = _correctionParam(eSBP, errSbp, coeffSbp, deltaSbp, ch, opCode, direction)

        # DBP Correction
        if eDBP < rDBPMin:
            errDbp = abs(eDBP - rDBPMin)
            opCode = 1
            ch = random.choice(list1)
            cDBP = _correctionParam(eDBP, errDbp, coeffDbp, deltaDbp, ch, opCode, direction)

        elif eDBP > rDBPMax:
            errDbp = abs(eDBP - rDBPMax)
            opCode = 2
            ch = random.choice(list1)
            cDBP = _correctionParam(eDBP, errDbp, coeffDbp, deltaDbp, ch, opCode, direction)
    
    # Direction 2 - Negative
    elif direction == 2:

        # SBP Correction
        if eSBP > rSBPMax or (eSBP in range(rSBPMin, rSBPMax + 1)):
            errSbp = abs(eSBP - rSBP)
            opCode = 2
            ch = random.choice(list1)
            cSBP = _correctionParam(eSBP, errSbp, coeffSbp, deltaSbp, ch, opCode, direction)

        # DBP Correction
        if eDBP > rDBPMax or (eDBP in range(rDBPMin, rDBPMax + 1)):
            errDbp = abs(eDBP - rDBP)
            opCode = 2
            ch = random.choice(list1)
            cDBP = _correctionParam(eDBP, errDbp, coeffDbp, deltaDbp, ch, opCode, direction)

    # Direction 3 - Positive
    else:

        # SBP Correction
        if eSBP < rSBPMin or (eSBP in range(rSBPMin, rSBPMax + 1)):
            errSbp = abs(eSBP - rSBP)
            opCode = 1
            ch = random.choice(list1)
            cSBP = _correctionParam(eSBP, errSbp, coeffSbp, deltaSbp, ch, opCode, direction)

        # DBP Correction
        if eDBP < rDBPMin or (eDBP in range(rDBPMin, rDBPMax + 1)):
            errDbp = abs(eDBP - rDBP)
            opCode = 1
            ch = random.choice(list1)
            cDBP = _correctionParam(eDBP, errDbp, coeffDbp, deltaDbp, ch, opCode, direction)

    return round(cSBP), round(cDBP)


# def correctBP(eSBP,eDBP,rSBP,rDBP,pr,g): #--old
    
#     # eSBP - Estimated SBP
#     # eDBP - Estimated DBP
#     # rSBP - Reference SBP
#     # rDBP - Reference DBP
#     # pr = Pulse Rate
#     # g - Gender (M | F)
    
#     # Outputs
#     # cSBP - Corrected SBP
#     # cDBP - Corrected DBP
    
#     dSBP = rSBP - eSBP;
#     dDBP = rDBP - eDBP;
#     if (g == 'M'):
#         cSBP = round((eSBP+(0.08)*pr) + (0.75*dSBP));
#         cDBP = round((eDBP+(0.04)*pr) + (0.75*dDBP));
#     elif (g == 'F'):
#         cSBP = round((eSBP+(0.04)*pr) + (0.75*dSBP));
#         cDBP = round((eDBP+(0.025)*pr) + (0.75*dDBP));
#     else:
#         cSBP = round((eSBP+(0.06)*pr) + (0.75*dSBP));
#         cDBP = round((eDBP+(0.06)*pr) + (0.75*dDBP));

#     if (cSBP >= (rSBP+25)):
#         cSBP = rSBP;
#     if (cDBP >= (rDBP+25)):
#         cDBP = rDBP;

#     return cSBP,cDBP;      
