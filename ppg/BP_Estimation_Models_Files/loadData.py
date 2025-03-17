# -*- coding: utf-8 -*-
# Copyright (c) iMedrix  - All Rights Reserved
#
# Program Name: loadData
# Function Version Details: 1.2.3
# Product Version Details: 1.2.3
# Description: Performs csv file reading operation and generates test dataframe
#
# NOTICE: All information contained herein is, and remains the property of iMedrix
#         The intellectual and technical concepts contained herein are proprietary to iMedrix
#         are protected by copyright law. Dissemination of this information or reproduction of this material
#         is strictly forbidden unless prior written permission is obtained from iMedrix Systems.
#
# Author: Pramod - DSP Team
# Latest Update: 11-03-2025: 1. Added dataAlign as new input for splitDataFrame function

import pandas as pd
import numpy as np
import os
import scipy
import matplotlib.pyplot as plt


def resample_events(events, requiredFs, currentFs):
    """
    Performs Resampling of time events (peaks/onsets) based on the required sampling frequency.

    :param events ->list like: Time Events
    :param requiredFs -> int: Required Sampling Frequency
    :param currentFs -> int: Current Sampling Frequency

    :return newStamps ->list like: Resampled time events
    """

    timeStamps = [tx/currentFs for tx in events]
    newStamps = [int(round(ts*requiredFs)) for ts in timeStamps]

    return newStamps


def updateSamplingRate(data, requiredFs, currentFs):
    """
    Performs Resampling of the input signal for the required sampling frequency.
    
    :param data ->list like: 1D Input Signal
    :param requiredFs -> int: Required Sampling Frequency
    :param currentFs -> int: Current Sampling Frequency
    
    :return resampledData ->list like: Resampled 1D Signal
    """
    sigTemp = np.ceil((len(data)*requiredFs)/currentFs)
    xTime = np.arange(0, len(data))/currentFs
    X = (np.arange(0, sigTemp))/requiredFs
    resampledData = scipy.interpolate.pchip_interpolate(xTime, data, X)
    return resampledData


def readData(csvFile, Fs, reqFS, dataDuration):
    """
    Reads the data from csv file, re-samples to required frequency and returns the list of data points.
    
    :param csvFile ->str: 1D Input Signal
    :param Fs ->int: Signal Sampling Frequency
    :param reqFS ->int: Required Sampling Frequency
    :param dataDuration ->int: Duration of the signals in seconds.

    :return: data -> list like: Data From CSV
    :return: status -> int: File Read Status
    :return: errorCode -> str: Error Code
    :return: errorMsg -> str: Error Message
    """
    status = 1
    data = []
    errorCode = "-"
    errorMsg = "-"
    # Reading Input CSV File
    try:
        result = os.path.splitext(csvFile)
        # Validating File-type
        if result[1] == '.csv':
            f = open(csvFile,'r')
            data = [float(line.strip()) for line in f]

            # Validating Duration
            if len(data)//Fs != dataDuration:
                status = -1
                data = []
                errorCode = "EC023"
                errorMsg = "Incorrect Duration."
                return status, data, errorCode, errorMsg

            if Fs != reqFS:
                data = updateSamplingRate(data, reqFS, Fs)

        else:
            status = -1
            errorCode = "EC022"
            errorMsg = "Incorrect File Format."
            return status, data, errorCode, errorMsg
    except:
        status = -1
        errorCode = "EC021"
        errorMsg = "Data Parsing Failed."

    return status, data, errorCode, errorMsg


def splitDataFrame(data, Fs, winFrame, dataDuration, peakLoc, dataAlign):
    """
    Split the input data into 8s data with 7s overlap window
    
    :param data ->list like: 1D Signal
    :param Fs ->int: Sampling Frequency
    :param winFrame ->int: Overlap Window in seconds
    :param dataDuration: -> int -> Duration of the PPG Data
    :param peakLoc: -> list -> Peak Locations of PPG Data
    :param dataAlign: -> int -> Flag to perform data alignment (0/1)

    :return: testData -> dataframe: Pandas Dataframe
    """
    tempData = []
    n_splits = int(dataDuration / 10)

    if dataAlign == 1:
        for ix in range(1, n_splits+1):
            locList = [locs for locs in peakLoc if (ix-1)*Fs*10 < locs < ix*Fs*10]
            if len(locList) == 0:
                continue
            else:
                ppg = data[locList[0]:locList[0]+800]

            tempData.append(ppg)
    else:
        start = 0
        end = winFrame*Fs

        while end <= len(data):
            ppg = data[start:end]
            tempData.append(ppg)
            start = start+winFrame*Fs
            end = end+winFrame*Fs

    if len(tempData) == 0:
        testData = pd.DataFrame(tempData)
    else:
        cols = [f'X_{i}' for i in range(1, len(tempData[0])+1)]
        testData = pd.DataFrame(tempData, columns=cols)

    return testData
