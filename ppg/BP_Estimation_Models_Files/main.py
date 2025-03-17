# -*- coding: utf-8 -*-
#  Copyright (c) iMedrix  - All Rights Reserved
#
# Program Name: main
# Function Version Details: 1.2.3
# Product Version Details: 1.2.3
# Description: Main function to read the csv data, load the model and estimate BP
#
# NOTICE: All information contained herein is, and remains the property of iMedrix
#         The intellectual and technical concepts contained herein are proprietary to iMedrix
#         are protected by copyright law. Dissemination of this information or reproduction of this material
#         is strictly forbidden unless prior written permission is obtained from iMedrix Systems.
#
# Author: Pramod - DSP Team
# Latest Update: 11-03-2025: 1. Added dataAlign as new input

from ppg.BP_Estimation_Models_Files import loadModel as model
from ppg.BP_Estimation_Models_Files import loadData as ip
from ppg.BP_Estimation_Models_Files import config as cf
from ppg.BP_Estimation_Models_Files import bpCorrection as bpc
from ppg.BP_Estimation_Models_Files import sanityCheck as sc
import sys
import json
import datetime
import numpy as np
import os



def getJsonString(timeStamp, sysVer, diaVer, testId,
                  meanSBP, meanDBP, medianSBP, medianDBP,
                  meanSBPc, meanDBPc, medianSBPc, medianDBPc,
                  errorCode, errorMsg):
    """
    :param timeStamp: -> str -> Execution Time Stamp (2024-12-19 12:29:07)
    :param sysVer: -> str -> Systolic Model Version (systolicModel_R13_V0-1_V1.2.2.1)
    :param diaVer: -> str -> Diastolic Model Version (diastolicModel_R13_V0-1_V1.2.2.1)
    :param testId: -> str -> Record ID ("Rec_001")

    :param meanSBP: -> int -> Mean of the SBP model estimates for 8s overlapped PPG data (122)
    :param meanDBP: -> int -> Mean of the DBP model estimates for 8s overlapped PPG data (62)
    :param medianSBP: -> int -> Median of the SBP model estimates for 8s overlapped PPG data (122)
    :param medianDBP: -> int -> Median of the DBP model estimates for 8s overlapped PPG data (62)
    :param meanSBPc: -> int -> Corrected SBP value using meanSBP (122)
    :param meanDBPc: -> int -> Corrected DBP value using meanSBP (62)
    :param medianSBPc: -> int -> Corrected SBP value using medianSBP (122)
    :param medianDBPc: -> int -> Corrected DBP value using medianDBP (62)
    :param errorCode: -> str -> Error code if any (''/'EC010')
    :param errorMsg: -> str -> Error message if any (''/'Unable to estimate SBP and DBP')
    """
    jsonDict = {"TimeStamp": timeStamp,
                "sbpModelVersion": sysVer,
                "dbpModelVersion": diaVer,
                "ID": testId,

                "meanSBP": meanSBP,
                "meanDBP": meanDBP,
                "medianSBP": medianSBP,
                "medianDBP": medianDBP,

                "meanSBPc": meanSBPc,
                "meanDBPc": meanDBPc,
                "medianSBPc": medianSBPc,
                "medianDBPc": medianDBPc,

                "errorCode": errorCode,
                "errorMsg": errorMsg}
    jsonStr = json.dumps(jsonDict, indent=4)
    return jsonStr


def estimateBP(testId, fileName, inputFS, modelType, refSBP, refDBP, pulseRate,
               gender, sqiInfo, bpLogicInfo, directionInfo, dataDuration, peakLoc, dataAlign):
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
                             -------------------------------------------
                          -> | Direction = 1 | Resting Side BP          |
                             -------------------------------------------
                          -> | Direction = 2 | Induced Low BP           |
                             -------------------------------------------
                          -> | Direction = 3 | Induced High BP          |
                             -------------------------------------------
                          -> | Direction = 0 | Direction not available  |
                             -------------------------------------------
    :param dataDuration: -> int -> Duration of the PPG Data (10/20/30...)
    :param peakLoc: -> list -> Peak Locations of PPG Data ( [53, 106, 152, 209, ...] )
    :param dataAlign: -> int -> Flag to perform data alignment (0/1)
    """
    # Initialization
    meanSBP = []
    meanDBP = []
    medianSBP = []
    medianDBP = []
    meanSBPc = []
    meanDBPc = []
    medianSBPc = []
    medianDBPc = []
    timeStamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Saving version number
    sysName, ext = os.path.splitext(cf.systolicBaseModel)
    diaName, ext = os.path.splitext(cf.diastolicBaseModel)
    sysVer = sysName + '_' + cf.prdVersion
    diaVer = diaName + '_' + cf.prdVersion

    # Input Data Validation
    allNotGood, errorCode, errorMsg = sc.inputValidation(testId, fileName, inputFS, modelType, refSBP, refDBP,
                                                         pulseRate, gender, sqiInfo, bpLogicInfo, directionInfo,
                                                         dataDuration, peakLoc, dataAlign)

    if allNotGood:
        result = getJsonString(timeStamp, sysVer, diaVer, testId,
                               meanSBP, meanDBP, medianSBP, medianDBP,
                               meanSBPc, meanDBPc, medianSBPc, medianDBPc,
                               errorCode, errorMsg)
        return result

    # Checking SQI and Pulse Rate to decide whether to estimate SBP and DBP or not.
    if (sqiInfo == 2 or sqiInfo == 0) and (pulseRate <= 50 or pulseRate >= 150):
        errorCode = 'EC010'
        errorMsg = 'Unable to estimate SBP and DBP.'
        result = getJsonString(timeStamp, sysVer, diaVer, testId,
                               meanSBP, meanDBP, medianSBP, medianDBP,
                               meanSBPc, meanDBPc, medianSBPc, medianDBPc,
                               errorCode, errorMsg)
        return result

    if modelType == 'B':
        systolicModel = cf.systolicBaseModel
        diastolicModel = cf.diastolicBaseModel
    elif modelType == 'F':
        systolicModel = cf.systolicFtModel
        diastolicModel = cf.diastolicFtModel
    else:
        errorCode = 'EC030'
        errorMsg = 'Wrong Model Selection'
        result = getJsonString(timeStamp, sysVer, diaVer, testId,
                               meanSBP, meanDBP, medianSBP, medianDBP,
                               meanSBPc, meanDBPc, medianSBPc, medianDBPc,
                               errorCode, errorMsg)
        return result

    reqFS = cf.reqFS

    windowFrame = cf.windowFrame

    sbp = []
    dbp = []

    # Input Data Parsing
    status, ppgData, errorCode, errorMsg = ip.readData(fileName, inputFS, reqFS, dataDuration)
    if status == -1:
        result = getJsonString(timeStamp, sysVer, diaVer, testId,
                               meanSBP, meanDBP, medianSBP, medianDBP,
                               meanSBPc, meanDBPc, medianSBPc, medianDBPc,
                               errorCode, errorMsg)
        return result

    # Resampling Locations based on required FS
    if inputFS != reqFS:
        peakLoc = ip.resample_events(peakLoc, reqFS, inputFS)

    # Creating 8s Aligned Data
    splitData = ip.splitDataFrame(ppgData, reqFS, windowFrame, dataDuration, peakLoc, dataAlign)

    if splitData.empty:
        errorCode = 'EC024'
        errorMsg = 'No valid data to estimate BP.'
        result = getJsonString(timeStamp, sysVer, diaVer, testId,
                               meanSBP, meanDBP, medianSBP, medianDBP,
                               meanSBPc, meanDBPc, medianSBPc, medianDBPc,
                               errorCode, errorMsg)
        return result

    # Predicting SBP and DBP Labels
    for i in range(len(splitData)):
        testData = splitData.iloc[i, :].astype(np.double)
        predSys = model.predictLabel(systolicModel, testData)
        sbp.append(predSys)
        predDia = model.predictLabel(diastolicModel, testData)
        dbp.append(predDia)

    # Generating Mean and Median BP Labels
    meanSBP = round(np.mean(sbp))
    meanDBP = round(np.mean(dbp))
    medianSBP = round(np.median(sbp))
    medianDBP = round(np.median(dbp))

    if refSBP == 9998 or refDBP == 9998 or pulseRate == 9998:
        meanSBPc = meanSBP
        meanDBPc = meanDBP
        medianSBPc = medianSBP
        medianDBPc = medianDBP
    else:
        if bpLogicInfo == 0:
            meanSBPc, meanDBPc = bpc.correctBP1(meanSBP, meanDBP, refSBP, refDBP, pulseRate, gender)
            medianSBPc, medianDBPc = bpc.correctBP1(medianSBP, medianDBP, refSBP, refDBP, pulseRate, gender)
        elif bpLogicInfo == 1:
            meanSBPc, meanDBPc = bpc.correctBP2(meanSBP, meanDBP, refSBP, refDBP, pulseRate, gender, directionInfo)
            medianSBPc, medianDBPc = bpc.correctBP2(medianSBP, medianDBP, refSBP, refDBP, pulseRate, gender, directionInfo)

    # Creating Successful JSON String
    result = getJsonString(timeStamp, sysVer, diaVer, testId,
                           meanSBP, meanDBP, medianSBP, medianDBP,
                           meanSBPc, meanDBPc, medianSBPc, medianDBPc,
                           errorCode, errorMsg)
    return result
