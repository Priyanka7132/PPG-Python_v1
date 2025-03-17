# -*- coding: utf-8 -*-
# Copyright (c) iMedrix  - All Rights Reserved
# Program Name: sanityCheck.py
# Function Version Details: V1.1
# Product Version Details: V1.2.3
# NOTICE: All information contained herein is, and remains the property of iMedrix
#         The intellectual and technical concepts contained herein are proprietary to iMedrix
#         are protected by copyright law. Dissemination of this information or reproduction of this materia
# Latest Update: 11-03-2025: 1. Added dataAlign as new input

from ppg.BP_Estimation_Models_Files import config as cf


def inputValidation(testId, fileName, inputFS, modelType, refSBP, refDBP, pulseRate,
                    gender, sqiInfo, bpLogicInfo, directionInfo, dataDuration, peakLoc,
                    dataAlign):

    """
    :param testId: -> str -> Record ID ("Rec_001")
    :param fileName: -> str -> Input CSV Filename ("Rec_001.csv or /path/to/Rec_001.csv")
    :param inputFS: -> int -> Input Data Sampling Frequency (500)
    :param modelType: -> str -> Basemodel/Finetune Model ("B/F")
    :param refSBP: -> int -> Reference SBP (120)
    :param refDBP: -> int -> Reference DBP (80)
    :param pulseRate: -> int/float -> Pulse Rate(60/60.0)
    :param gender: -> str -> Gender ("M/F/N")
    :param sqiInfo: -> int -> SQI information of denoise data (1/2/0)
    :param bpLogicInfo: -> int -> BP Correction Logic Information (0/1)
    :param directionInfo: -> int -> Direction Information (1/2/3)
    :param dataDuration: -> int -> Duration of the PPG Data (10/20/30...)
    :param peakLoc: -> list / int -> Input Peak Locations List
    :param dataAlign: -> int -> Flag to perform data alignment (0/1)
    """

    f = False

    f1 = (not (isinstance(fileName, str)) or not (isinstance(testId, str)) or not (isinstance(inputFS, int))
          or not (isinstance(modelType, str)) or not (isinstance(refSBP, int)) or not (isinstance(refDBP, int)) or
          not (isinstance(pulseRate, int) or isinstance(pulseRate, float)) or not (isinstance(gender, str)) or
          not (isinstance(sqiInfo, int)) or not (isinstance(bpLogicInfo, int)) or
          not (isinstance(directionInfo, int)) or not (isinstance(dataDuration, int)) or
          not (isinstance(peakLoc, list) or not isinstance(peakLoc, int)) or not (isinstance(dataAlign, int)))
    if f1:
        errorCode = 'EC041'
        errorMsg = 'Wrong format for one/multiple inputs'
        f = True
        return f, errorCode, errorMsg

    f2 = dataDuration >= cf.minDuration
    if not f2:
        errorCode = 'EC041'
        errorMsg = 'Duration is less than 10s'
        f = True
        return f, errorCode, errorMsg

    rem = dataDuration % cf.minDuration
    if not rem == 0:
        errorCode = 'EC042'
        errorMsg = 'Duration is not a multiple of 10'
        f = True
        return f, errorCode, errorMsg

    errorCode = ''
    errorMsg = ''
    return f, errorCode, errorMsg

