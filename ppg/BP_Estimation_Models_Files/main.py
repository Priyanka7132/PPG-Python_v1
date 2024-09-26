##%% Copyright (c) iMedrix  - All Rights Reserved
##%
##% Program Name: main
##% Product Version Details: 1.0
##% Description: Main function to read the csv data, load the model and estimate BP
##%
##% NOTICE: All information contained herein is, and remains the property of iMedrix
##%         The intellectual and technical concepts contained herein are proprietary to iMedrix
##%         are protected by copyright law. Dissemination of this information or reproduction of this material
##%         is strictly forbidden unless prior written permission is obtained from iMedrix Systems.
##%
##% Author: Pramod - DSP Team
##% Latest Update:

from ppg.BP_Estimation_Models_Files import loadModel as model
from ppg.BP_Estimation_Models_Files import loadData as ip
from ppg.BP_Estimation_Models_Files import config as cf
from ppg.BP_Estimation_Models_Files import bpCorrection as bpc
import sys
import json
import datetime
import numpy as np
import os


def getJsonString(timeStamp,sysVer,diaVer,testId,meanSBP,meanDBP,medianSBP,medianDBP,meanSBPc,meanDBPc,medianSBPc,medianDBPc,errorCode,errorMsg):
    jsonDict = {"TimeStamp":timeStamp,
                "sbpModelVersion":sysVer,
                "dbpModelVersion":diaVer,
                "ID":testId,
                "meanSBP":meanSBP,
                "meanDBP":meanDBP,
                "medianSBP":medianSBP,
                "medianDBP":medianDBP,

                "meanSBPc":meanSBPc,
                "meanDBPc":meanDBPc,
                "medianSBPc":medianSBPc,
                "medianDBPc":medianDBPc,

                "errorCode":errorCode,
                "errorMsg":errorMsg}
    jsonStr = json.dumps(jsonDict,indent=4)
    return jsonStr

def estimateBP(testId,fileName,inputFS,modelType,refSBP,refDBP,heartRate,gender,sqiInfo):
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

    # Checking SQI and Pulse Rate to decide whether to estimate SBP and DBP or not.
    if (sqiInfo == 2 or sqiInfo == 0) and (heartRate<=50 or heartRate>=150):

        print("here1")
        errorCode = 'EC010'
        errorMsg = 'Unable to estimate SBP and DBP.'
        sysVer = ''
        diaVer = ''
        result = getJsonString(timeStamp, sysVer, diaVer, testId,
                               meanSBP, meanDBP, medianSBP, medianDBP,
                               meanSBPc, meanDBPc, medianSBPc, medianDBPc,
                               errorCode, errorMsg)

        print("result new:",result)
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
        sysVer = ''
        diaVer = ''
        result = getJsonString(timeStamp, sysVer, diaVer, testId,
                               meanSBP, meanDBP, medianSBP, medianDBP,
                               meanSBPc,meanDBPc,medianSBPc,medianDBPc,
                               errorCode, errorMsg)
        return result

    reqFS = cf.reqFS
    dataDuration = cf.dataDuration
    windowFrame = cf.windowFrame

    sysName,ext = os.path.splitext(systolicModel)
    diaName,ext = os.path.splitext(diastolicModel)
    
    # sysVer = sysName[-4:]
    # diaVer = diaName[-4:]

    sysVer = sysName
    diaVer = diaName

    sbp = []
    dbp = []

    # # Input Arguments Validation
    # if len(sys.argv) != 4:
    #     errorCode = 'EC010'
    #     errorMsg = 'Insufficient Input Arguments'
    #     result = getJsonString(timeStamp,sysVer,diaVer,testId,
    #                                meanSBP,meanDBP,medianSBP,medianDBP,
    #                                errorCode,errorMsg)
    #     return result

    # Input Data Parsing
    status,ppgData,errorCode,errorMsg = ip.readData(fileName,inputFS,reqFS,dataDuration)
    if status == -1:
        result = getJsonString(timeStamp,sysVer,diaVer,testId,
                                   meanSBP,meanDBP,medianSBP,medianDBP,
                                   meanSBPc,meanDBPc,medianSBPc,medianDBPc,
                                   errorCode,errorMsg)
        return result

    # Creating 8s Test Data
    splitData = ip.splitDataFrame(ppgData,reqFS,windowFrame)

    # Predicting SBP and DBP Labels
    for i in range(len(splitData)):
        testData = splitData.iloc[i,:].astype(np.double)
        predSys = model.predictLabel(systolicModel,testData)
        sbp.append(predSys)
        predDia = model.predictLabel(diastolicModel,testData)
        dbp.append(predDia)

    # Generating Mean and Median BP Labels
    meanSBP = round(np.mean(sbp))
    meanDBP = round(np.mean(dbp))
    medianSBP = round(np.median(sbp))
    medianDBP = round(np.median(dbp))


    # If either of rSPB rDBP PR or gender is empty, correctedBP = estimatedBP
    if refSBP == 9998 or refDBP == 9998 or heartRate == 9998:
        meanSBPc = meanSBP
        meanDBPc = meanDBP
        medianSBPc = medianSBP
        medianDBPc = medianDBP
    else:
        meanSBPc,meanDBPc = bpc.correctBP(meanSBP,meanDBP,refSBP,refDBP,heartRate,gender)
        medianSBPc,medianDBPc = bpc.correctBP(medianSBP,medianDBP,refSBP,refDBP,heartRate,gender)
        

    # Creating Successful JSON String
    result = getJsonString(timeStamp,sysVer,diaVer,testId,
                               meanSBP,meanDBP,medianSBP,medianDBP,
                               meanSBPc,meanDBPc,medianSBPc,medianDBPc,
                               errorCode,errorMsg)
    return result
        
