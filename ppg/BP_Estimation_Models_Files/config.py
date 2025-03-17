# -*- coding: utf-8 -*-
# Copyright (c) iMedrix  - All Rights Reserved
#
# Program Name: config
# Function Version Details: 1.3
# Product Version Details: 1.2.3
# Description: Default Parameters used for BP Estimation
#
# NOTICE: All information contained herein is, and remains the property of iMedrix
#         The intellectual and technical concepts contained herein are proprietary to iMedrix
#         are protected by copyright law. Dissemination of this information or reproduction of this material
#         is strictly forbidden unless prior written permission is obtained from iMedrix Systems.
#
# Author: Pramod - DSP Team
# Latest Update: 11-03-2025: Changed the Systolic and Diastolic Base Models and updated reqFs to 100.

prdVersion = 'V1.2.3'

systolicBaseModel = './ppg/BP_Estimation_Models_Files/systolicModel_R26_V0-1.onnx'
diastolicBaseModel = './ppg/BP_Estimation_Models_Files/diastolicModel_R26_V0-1.onnx'

systolicFtModel = './ppg/BP_Estimation_Models_Files/systolicModel_FT_R12-6_V0-1.onnx'
diastolicFtModel = './ppg/BP_Estimation_Models_Files/diastolicModel_FT_R12-6_V0-1.onnx'

reqFS = 100  # Changed to 100 from 500
windowFrame = 8
minDuration = 10

class config():

    def __init__(self,productVer = prdVersion, sbpBaseModel=systolicBaseModel, dbpBaseModel=diastolicBaseModel,
                 minTime = minDuration, sbpFtModel=systolicFtModel, dbpFtModel=diastolicFtModel, requiredFs=reqFS,
                 winFrame=windowFrame):
        self.var
