##%% Copyright (c) iMedrix  - All Rights Reserved
##%
##% Program Name: config
##% Product Version Details: 1.0
##% Description: Default Parameters used for BP Estimation
##%
##% NOTICE: All information contained herein is, and remains the property of iMedrix
##%         The intellectual and technical concepts contained herein are proprietary to iMedrix
##%         are protected by copyright law. Dissemination of this information or reproduction of this material
##%         is strictly forbidden unless prior written permission is obtained from iMedrix Systems.
##%
##% Author: Pramod - DSP Team
##% Latest Update:

# systolicBaseModel = './ppg/BP_Estimation_Models_Files/systolicModel_R11-1_V0-1.onnx'
# diastolicBaseModel = './ppg/BP_Estimation_Models_Files/diastolicModel_R11-1_V0-1.onnx'

# systolicBaseModel = './ppg/BP_Estimation_Models_Files/systolicModel_R12-6_V0-1.onnx'
# diastolicBaseModel = './ppg/BP_Estimation_Models_Files/diastolicModel_R12-6_V0-1.onnx'

prdVersion = 'V1.2.2.1'
systolicBaseModel = './ppg/BP_Estimation_Models_Files/systolicModel_R13_V0-1.onnx'
diastolicBaseModel = './ppg/BP_Estimation_Models_Files/diastolicModel_R13_V0-1.onnx'


# systolicFtModel = './ppg/BP_Estimation_Models_Files/systolicModel_FT_R11-1_V0-1.onnx'
# diastolicFtModel = './ppg/BP_Estimation_Models_Files/diastolicModel_FT_R11-1_V0-1.onnx'

# systolicFtModel = './ppg/BP_Estimation_Models_Files/systolicModel_FT_R11-1_V0-3.onnx'
# diastolicFtModel = './ppg/BP_Estimation_Models_Files/diastolicModel_FT_R11-1_V0-3.onnx'
# systolicFtModel = './ppg/BP_Estimation_Models_Files/systolicModel_FT_R9-5_V0-2.onnx'
# diastolicFtModel = './ppg/BP_Estimation_Models_Files/diastolicModel_FT_R9-5_V0-2.onnx'
systolicFtModel = './ppg/BP_Estimation_Models_Files/systolicModel_FT_R12-6_V0-1.onnx'
diastolicFtModel = './ppg/BP_Estimation_Models_Files/diastolicModel_FT_R12-6_V0-1.onnx'


reqFS = 500
windowFrame = 8
minDuration = 10

class config():

    def __init__(self,productVer = prdVersion, sbpBaseModel=systolicBaseModel, dbpBaseModel=diastolicBaseModel,
                 minTime = minDuration, sbpFtModel=systolicFtModel, dbpFtModel=diastolicFtModel, requiredFs=reqFS,
                 winFrame=windowFrame):
        self.var
