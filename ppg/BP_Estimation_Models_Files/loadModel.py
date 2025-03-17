# -*- coding: utf-8 -*-
# Copyright (c) iMedrix  - All Rights Reserved
#
# Program Name: loadModel
# Function Version Details: 1.1
# Product Version Details: 1.2.3
# Description: Loads onnx model into the runtime and performs BP Estimation.
#
# NOTICE: All information contained herein is, and remains the property of iMedrix
#         The intellectual and technical concepts contained herein are proprietary to iMedrix
#         are protected by copyright law. Dissemination of this information or reproduction of this material
#         is strictly forbidden unless prior written permission is obtained from iMedrix Systems.
#
# Author: Pramod - DSP Team
# Latest Update: 16-12-2024: Updated Product Version Details to 1.2.2.1

import onnxruntime as rt
import onnx
import numpy as np
import pandas as pd


def predictLabel(onnx_path, test_data):
    """
    The function `testOnnx` takes an ONNX model path and test data as input, it predicts the output
    for a single input sample. It is used when the user needs just the predicted output for a single
    input sample. The test_data parameter is a 1-dimentional list or array containing the input data 
    for the ONNX.

    :param onnx_path: The `onnx_path` parameter is the file path to the ONNX model file. This file
    contains the trained model that you want to use for prediction
    :param test_data: The `test_data` parameter is a list or array containing the input data for the
    ONNX model. It should be a 1-dimensional array or list
    :return: The function returns the predicted value for the input data.
    """

    test_data = np.array(test_data)
    test_data = test_data.reshape(1, test_data.shape[0], 1)
    providers = ['CPUExecutionProvider']
    model = onnx.load(onnx_path)
    session = rt.InferenceSession(
        model.SerializeToString(), providers=providers)
    output_name = [output.name for output in model.graph.output]
    pred_onnx = session.run(output_name, {'input': test_data})[0]
    return pred_onnx[0][0]
