import os
import uuid
import json
import subprocess
import re

# from fidelius_utils import getFideliusVersion

# def getFideliusVersion():
#     dirname = os.path.dirname(os.path.abspath(__file__))
#     with open(os.path.join(dirname, '../../build.gradle')) as f:
#         gradleBuildContent = f.read()

#     version, *_ = re.findall("\d+\.\d+\.\d+", gradleBuildContent)
#     return version

fideliusVersion = '1.2.0'#getFideliusVersion()
dirname = os.path.dirname(os.path.abspath(__file__))
binPath = os.path.join(
    dirname, f'../fidelius-cli-{fideliusVersion}/bin/fidelius-cli'
)


def execFideliusCli(args):    
    # fideliusCommand = [binPath] + args #uncomment for linux dynamic path
    # fideliusCommand = ['F:\\Office Work\\Helyxon\\Environment\\PPG\\PPG-Python\\ppg\\fidelius\\fidelius-cli-1.2.0\\bin\\fidelius-cli.bat']+args #uncomment for windows local file
    fideliusCommand = ['/home/PPG-Python/ppg/fidelius/fidelius-cli-1.2.0/bin/fidelius-cli']+ args #-- server direct file location
    result = subprocess.run(
        fideliusCommand, stdout=subprocess.PIPE, encoding='UTF-8'
    )
    try:
        return json.loads(result.stdout)
    except:
        print(
            f'ERROR · execFideliusCli · Command: {" ".join(args)}\n{result.stdout}'
        )


def getEcdhKeyMaterial():
    result = execFideliusCli(['gkm'])
    return result


def writeParamsToFile(*params):
    fileContents = '\n'.join(params)
    filePath = os.path.join(dirname, 'temp', f'{str(uuid.uuid4())}.txt')
    os.makedirs(os.path.dirname(filePath), exist_ok=True)
    f = open(filePath, 'a')
    f.write(fileContents)
    f.close()
    return filePath


def removeFileAtPath(filePath):
    os.remove(filePath)


def encryptData(encryptParams):
    paramsFilePath = writeParamsToFile(
        'e',
        encryptParams['stringToEncrypt'],
        encryptParams['senderNonce'],
        encryptParams['requesterNonce'],
        encryptParams['senderPrivateKey'],
        encryptParams['requesterPublicKey']
    )
    result = execFideliusCli(['-f', paramsFilePath])
    removeFileAtPath(paramsFilePath)
    return result


def decryptData(decryptParams):
    paramsFilePath = writeParamsToFile(
        'd',
        decryptParams['encryptedData'],
        decryptParams['requesterNonce'],
        decryptParams['senderNonce'],
        decryptParams['requesterPrivateKey'],
        decryptParams['senderPublicKey']
    )
    result = execFideliusCli(['-f', paramsFilePath])
    removeFileAtPath(paramsFilePath)
    return result

def Encryptor(stringToEncrypt,receiver_public_key,receiver_nonce_key,sender_private_key,sender_nonce):
    encryptionResult = encryptData({
        'stringToEncrypt': stringToEncrypt,
        'requesterPublicKey': receiver_public_key,
        'requesterNonce': receiver_nonce_key,
        'senderPrivateKey': sender_private_key,
        'senderNonce': sender_nonce
    })
    return encryptionResult
 
def Decryptor(encryptedData, receiver_nonce_key, sender_nonce, receiver_private_key, sender_public_key):
    decryptionResult = decryptData({
        'encryptedData': encryptedData,
        'requesterNonce': receiver_nonce_key,
        'senderNonce': sender_nonce,
        'requesterPrivateKey': receiver_private_key,
        'senderPublicKey': sender_public_key
    })
    return decryptionResult
