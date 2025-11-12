from flask import Flask,request,jsonify,send_file,Response
from flask import Blueprint
from ppg import datastore as database
import uuid
from datetime import datetime,timedelta
import time
import hashlib
import base64
import secrets
import binascii
from functools import wraps
import json
from ppg.BP_Estimation_Models_Files import main as onnx_model
from ppg.fidelius import fidelius
import os
import subprocess
import shutil
import pandas as pd
from urllib.parse import unquote
import requests
from bson import ObjectId
from ast import literal_eval
# from packaging import version
from dateutil.relativedelta import relativedelta
from packaging import version

service_url = Blueprint('service_url', __name__)
PPG_COMPUTE_SERVER = 'http://13.232.155.232:5000/service' #aws compute prod server
# PPG_COMPUTE_SERVER = 'http://localhost:5002/service' #digital ocean dev server

@service_url.route("/")
def home():
	return "Successfully runnig!"

#function to validate request
def account(param):
	@wraps(param)
	def account(*args, **kwargs):
		if validate_bearer_token(request):
			return validate_bearer_token(request)
		else:
			pass
		return param(*args, **kwargs)

	return account

#create_patient_profile
@service_url.route("/create/patient/profile", methods=['POST'])
@account
def create_patient_profile():
	try:
		input_json = request.get_json(force=True)
		current_time = datetime.now()

		if 'user_name' not in input_json:
			return jsonify({'success' : 0, 'message' : 'user_name is missing'})

		if 'phone_number' not in input_json:
			return jsonify({'success' : 0, 'message' : 'phone_number is missing'})

		uhid = input_json['uhid']
		# uhid =encrypt_raw_data(input_json['uhid'])#input_json['uhid'] #uhid encryption
		phone_number = input_json['phone_number']
		# phone_number=encrypt_raw_data(input_json['phone_number'])#input_json['phone_number']
		mr_number = (input_json['mr_number']).upper()
		# mr_number=encrypt_raw_data(mr_number)#input_json['phone_number']

		check_profile=database.check_patient_demographics(uhid,phone_number)

		if check_profile == 0:

			# try:
			# 	new_mr=generate_mr_number()
			# except Exception as e:
			# 	new_mr=None
			# 	print("mr issue:",e)

			if len(input_json['mr_number'])!=0:
				check_mr = database.check_patient_mr((mr_number))
				if check_mr == 1:
					return jsonify({'success' : 0, 'message' : 'mr_number already exist'})
				else:
					new_mr = (input_json['mr_number']).upper()
			else:
				new_mr = (input_json['mr_number'])

			if 'address' not in input_json:
				input_json['address']=""

			if 'ethnicity' not in input_json:
				input_json['ethnicity']=""

			if 'country_code' not in input_json:
				input_json['country_code']=""

			if 'notes' not in input_json:
				input_json['notes']=""

			input_data={"id":str(uuid.uuid4()), "created_at":current_time, "modified_at":current_time, "first_name": input_json['first_name'],"last_name": input_json['last_name'],"phone_number": input_json['phone_number'],"email": input_json['email'],"avatar": input_json['avatar'], "uhid": input_json['uhid'],"gender":(input_json['gender']).lower(),"dob":input_json['dob'],"age":input_json['age'],"age_in_days":input_json['age_in_days'],"user_name": input_json['user_name'],"mr_number":new_mr,"is_active":True,"address":input_json['address'],"ethnicity":input_json['ethnicity'],"country_code":input_json['country_code']}

			# input_data=encrypt_raw_data(input_data)

			create_data=database.create_patient_demographics(input_data)
			create_data=database.create_patient_demographics_log(input_data)

			if 'chief_complaint' not in input_json:
				input_json['chief_complaint']=""

			if 'observation_per_visit' not in input_json:
				input_json['observation_per_visit']=3

			input_data2={"id":str(uuid.uuid4()), "created_at":current_time, "modified_at":current_time,"patient_profile_id":input_data['id'], "uhid":input_json['uhid'], "health_status":input_json['health_status'],'medical_history':input_json['medical_history'],"consent_obtained":input_json['consent_obtained'],"calibration_needed":input_json['calibration_needed'],'calibration_protocol':input_json['calibration_protocol'],"observation_per_visit":input_json["observation_per_visit"],"chief_complaint":input_json['chief_complaint'],"is_active":True,"notes":input_json['notes']}
			create_health_data=database.create_patient_healthrecord(input_data2)


			input_data3={"id":str(uuid.uuid4()), "created_at":current_time, "modified_at":current_time,"patient_profile_id":input_data['id'],"operator_name":input_json['operator_name'], "device_details":input_json['device_details'], "device_address":input_json['device_address'], "device_brand":input_json['device_brand'],"site_name":input_json['site_name'],"is_active":True}
			if database.check_patient_sitedetails(input_data['id'])==0:
				create_site_data=database.create_patient_sitedetails(input_data3)


			try:
				url = PPG_COMPUTE_SERVER+'/create/patient/profile'
				headers = {
				'Content-Type': 'application/json'
				}

				input_data['created_at']=str(input_data['created_at'])
				input_data['modified_at']=str(input_data['modified_at'])
				input_data2['created_at']=str(input_data2['created_at'])
				input_data2['modified_at']=str(input_data2['modified_at'])
				input_data3['created_at']=str(input_data3['created_at'])
				input_data3['modified_at']=str(input_data3['modified_at'])

				del(input_data['_id'])
				del(input_data2['_id'])
				del(input_data3['_id'])

				compute_payload = {"demographics":input_data,"health_record":input_data2,"patient_sitedetails":input_data3}

				post_data=compute_payload
				response = requests.post(url, data=json.dumps(post_data))
				content = ((response.content).decode("utf-8"))
				# return response
			except Exception as e:
				print("eee:",e)

			return jsonify({"success":1,"message":"created successfully"})
		else:
			return jsonify({"success":0,"message":"profile already exist for this uhid"})

	except Exception as e:
		print("e1:",e)
		return jsonify({"success":0,"message":"unable to create"})

def generate_mr_number():
	try:
		last_mr = database.last_patient_mr()
		if last_mr == None:
			new_mr_number = 'MR1'
		else:
			last_mr_number = int(last_mr[2:])
			new_mr_number = 'MR'+str(last_mr_number+1)
		check_mr = database.check_patient_mr(new_mr_number)
		if check_mr == 1:
			new_mr_status=0
			while(new_mr_status==0):
				current_mr_number = int(new_mr_number[2:])
				new_mr_number = 'MR'+str(current_mr_number+1)
				check_mr = database.check_patient_mr(new_mr_number)
				if check_mr == 1:
					continue
				else:
					new_mr_status=1
					break
		else:
			pass
		return new_mr_number
	except Exception as e:
		print("eeee:",e)
		return None

#get_patient_profile
@service_url.route("/get/patient/profile", methods=['GET'])
@account
def get_patient_profile():
	try:
		uhid=request.args.get('uhid',None)
		phone_number=request.args.get('phone_number',None)
		mr_number=request.args.get('mr_number',None)
		user_name=request.args.get('user_name',None)
		if user_name != None:
			user_name=unquote(user_name)


		# if uhid != None:
		# 	uhid =encrypt_raw_data(uhid)#input_json['uhid'] #uhid encryption
		# if phone_number != None:
		# 	phone_number=encrypt_raw_data(phone_number)#input_json['phone_number']
		# if mr_number != None:
		# 	mr_number=encrypt_raw_data(mr_number)#input_json['phone_number']
		# if user_name != None:
		# 	user_name=encrypt_raw_data(user_name)#input_json['phone_number']

		get_profile=database.get_patient_demographics(uhid,phone_number,mr_number,user_name)
		# get_profile = [decrypt_raw_data(get_profile[0])] #decrypt already encrypted data

		uhid=get_profile[0]['uhid']

		try:
			if 'chief_complaint' not in get_profile[0]:
				get_profile[0]['chief_complaint']=""

			if 'address' not in get_profile[0]:
				get_profile[0]['address']=""

			if 'ethnicity' not in get_profile[0]:
				get_profile[0]['ethnicity']=""

			if 'country_code' not in get_profile[0]:
				get_profile[0]['country_code']=""

			if 'notes' not in get_profile[0]:
				get_profile[0]['notes']=""

		except :
			pass

		try:
			uhid=get_profile[0]['uhid']
			health_data=get_patienthealth_record(uhid)
			get_profile[0]['health_status']=health_data[0]['health_status']
		except Exception as e:
			print("e:",e)
			get_profile[0]['health_status']=""
			pass

		try:
			vital_data = database.get_patient_vitals(uhid)[0]
			if 'wrist_size' not in vital_data:
				vital_data['wrist_size']=""

			if 'bp_dia2' not in vital_data:
				vital_data['bp_dia2']=""

			if 'bp_sys2' not in vital_data:
				vital_data['bp_sys2']=""

			if 'bp2' not in vital_data:
				vital_data['bp2']=""
				
			get_profile[0]['vital_details'] = vital_data
		except Exception as e:
			get_profile[0]['vital_details']={}

		try:
			health_record=get_patienthealth_record(uhid)
			get_profile[0]['health_record']=health_record[0]
			get_profile[0]['observation_per_visit']=health_record[0]['get_patienthealth_record']
		except Exception as e:
			get_profile[0]['health_record']={}
			get_profile[0]['observation_per_visit']=3

		try:
			site_details=database.get_patient_sitedetails(get_profile[0]['id'])
			get_profile[0]['operator_name']=site_details[0]['operator_name']
			get_profile[0]['device_details']=site_details[0]['device_details']
			get_profile[0]['device_address']=site_details[0]['device_address']
			get_profile[0]['device_brand']=site_details[0]['device_brand']
			get_profile[0]['site_name']=site_details[0]['site_name']
		except Exception as e:
			print("e:",e)
			pass

		try:
			get_profile[0]['calibration_overall_status']=getpatient_calibration(uhid)[0]['calibration_overall_status']
		except Exception as e:
			print("e:",e)
			get_profile[0]['calibration_overall_status']=False
			pass

		return jsonify({"success":1,"message":get_profile})
	except Exception as e:
		print("e2:",e)
		return jsonify({"success":0,"message":"unable to get"})


#get_patient_profile by name search
@service_url.route("/get/patient/namesearch", methods=['GET'])
@account
def get_patient_name_search():
	try:
		uhid=request.args.get('uhid',None)
		user_name=request.args.get('user_name',None)
		phone_number=request.args.get('phone_number',None)
		mr_number=request.args.get('mr_number',None)

		# if uhid != None:
		# 	uhid =encrypt_raw_data(uhid)#input_json['uhid'] #uhid encryption
		# if phone_number != None:
		# 	phone_number=encrypt_raw_data(phone_number)#input_json['phone_number']
		# if mr_number != None:
		# 	mr_number=encrypt_raw_data(mr_number)#input_json['phone_number']
		# if user_name != None:
		# 	user_name=encrypt_raw_data(user_name)#input_json['phone_number']

		get_profile=database.get_patient_demographics(uhid,phone_number,mr_number,user_name)

		for i in get_profile:
			# i = decrypt_raw_data(i) #decrypt already encrypted data
			uhid=i['uhid']

			try:
				health_data=get_patienthealth_record(uhid)
				i['health_status']=health_data[0]['health_status']
			except Exception as e:
				print("e:",e)
				i['health_status']=""
				pass

			try:
				vital_data = database.get_patient_vitals(uhid)[0]
				i['vital_details'] = vital_data
			except Exception as e:
				i['vital_details']={}

			try:
				health_record=get_patienthealth_record(uhid)
				i['health_record']=health_record[0]
				get_profile[0]['observation_per_visit']=health_record[0]['get_patienthealth_record']
			except Exception as e:
				i['health_record']={}
				get_profile[0]['observation_per_visit']=3

			try:
				site_details=database.get_patient_sitedetails(i['id'])
				i['operator_name']=site_details[0]['operator_name']
				i['device_details']=site_details[0]['device_details']
				i['device_address']=site_details[0]['device_address']
				i['device_brand']=site_details[0]['device_brand']
				i['site_name']=site_details[0]['site_name']
			except Exception as e:
				print("e:",e)
				pass

			try:
				i['calibration_overall_status']=getpatient_calibration(uhid)[0]['calibration_overall_status']
			except Exception as e:
				print("e:",e)
				i['calibration_overall_status']=False
				pass
				
		return jsonify({"success":1,"message":get_profile})
	except Exception as e:
		print("e2:",e)
		return jsonify({"success":0,"message":"unable to get"})


#update_patient_profile
@service_url.route("/update/patient/profile", methods=['POST'])
@account
def update_patient_profile():
	try:
		input_json = request.get_json(force=True)
		current_time = datetime.now()

		if 'address' not in input_json:
			input_json['address']=""

		if 'ethnicity' not in input_json:
			input_json['ethnicity']=""

		if 'country_code' not in input_json:
			input_json['country_code']=""

		if 'notes' not in input_json:
			input_json['notes']=""

		input_data={"id":input_json['id'], "modified_at":current_time, "first_name": input_json['first_name'],"last_name": input_json['last_name'], "phone_number": input_json['phone_number'],"email": input_json['email'],"avatar": input_json['avatar'], "gender":(input_json['gender']).lower(),"dob":input_json['dob'],"age_in_days":input_json['age_in_days'],"user_name": input_json['user_name'],"age":input_json['age'],"mr_number":input_json['mr_number'],"address":input_json['address'],"ethnicity":input_json['ethnicity'],"country_code":input_json['country_code'],"notes":input_json['notes']}

		# input_data=encrypt_raw_data(input_data) #uhid encryption
		update_data=database.update_patient_demographics(input_data)

		if update_data==0:
			return jsonify({"success":0,"message":"record not exist"})
		
		input_data['created_at']=current_time
		input_data['id']=str(uuid.uuid4())
		create_data=database.create_patient_demographics_log(input_data)

		try:
			url = PPG_COMPUTE_SERVER+'/update/patient/profile'
			headers = {
			'Content-Type': 'application/json'
			}

			response = requests.request("POST", url, headers=headers, data=input_data)
		except Exception as e:
			print("eee:",e)

		return jsonify({"success":1,"message":"updated successfully"})
	except Exception as e:
		print("e3:",e)
		return jsonify({"success":0,"message":"unable to update"})

#update_patient_all type of heath records
@service_url.route("/update/patient/health/record", methods=['POST'])
@account
def update_patient_health_record():
	try:
		input_json = request.get_json(force=True)
		current_time = datetime.now()

		if 'chief_complaint' not in input_json:
			input_json['chief_complaint']=""

		if 'notes' not in input_json:
			input_json['notes']=""

		if 'observation_per_visit' not in input_json:
			input_json['observation_per_visit']=3
			
		try:
			url = PPG_COMPUTE_SERVER+'/update/patient/health/record'
			headers = {
			'Content-Type': 'application/json'
			}

			response = requests.request("POST", url, headers=headers, data=input_json)
			print("response:",response)
			# return response
		except Exception as e:
			print("eee:",e)
			#return jsonify({"success":0,"message":"unable to updae"})

		if database.check_patient_healthrecord(input_json['uhid']) == 1:
			input_data={"modified_at":current_time, "uhid":input_json['uhid'], "health_status":input_json['health_status'],'medical_history':input_json['medical_history'],"consent_obtained":input_json['consent_obtained'],"calibration_needed":input_json['calibration_needed'],'calibration_protocol':input_json['calibration_protocol'],'observation_per_visit':input_json['observation_per_visit'],"chief_complaint":input_json['chief_complaint'],"notes":input_json['notes']}
			update_data=database.update_patient_healthrecord(input_data)
		else:
			return jsonify({"success":0,"message":"record not exist"})

		if update_data==0:
			return jsonify({"success":0,"message":"record not exist"})

		return jsonify({"success":1,"message":"updated successfully"})
	except Exception as e:
		print("e3:",e)
		return jsonify({"success":0,"message":"unable to update"})


#get_patient_profile
@service_url.route("/get/patient/health/record", methods=['GET'])
@account
def get_patient_health_record():
	try:
		uhid=request.args.get('uhid',None)
		get_profile=get_patienthealth_record(uhid)
		vital_data = database.get_patient_vitals(uhid)
		get_profile[0]['vital_details'] = vital_data
		return jsonify({"success":1,"message":get_profile})
	except Exception as e:
		print("e2:",e)
		return jsonify({"success":0,"message":"unable to get"})

#get_patient_profile
def get_patienthealth_record(uhid):
	try:
		# uhid=request.args.get('uhid')
		get_profile=database.get_patient_healthrecord(uhid)
		return get_profile
	except Exception as e:
		print("e2:",e)
		return "unable to get"

#create_operator_profile
@service_url.route("/create/operator/profile", methods=['POST'])
@account
def create_operator_profile():
	try:
		input_json = request.get_json(force=True)
		current_time = datetime.now()

		if 'phone_number' not in input_json:
			return jsonify({'success' : 0, 'message' : 'phone_number is missing'})

		if 'user_name' not in input_json:
			return jsonify({'success' : 0, 'message' : 'user_name is missing'})

		if database.check_operator_demographics((input_json['user_name']).lower(),None) ==1:
			return jsonify({'success' : 0, 'message' : 'user_name already exist'})

		try:
			input_json['user_type']
		except:
			input_json['user_type'] = 'operator'


		input_data={"id":str(uuid.uuid4()), "created_at":current_time, "modified_at":current_time, "first_name": input_json['first_name'],"last_name": input_json['last_name'],"user_name": (input_json['user_name']).lower(), "phone_number": input_json['phone_number'],"email": input_json['email'], "avatar": input_json['avatar'], "department": input_json['department'], "gender":(input_json['gender']).lower(),"dob":input_json['dob'],"is_active":True,"user_type":(input_json['user_type']).lower()}

		create_profile=database.create_operator_demographics(input_data)

		password=encode_md5(input_json['password'])

		credentials_detils={"id":str(uuid.uuid4()), "created_at":current_time, "modified_at":current_time, "operator_profile_id":input_data['id'], "user_name":(input_json['user_name']).lower(), "password":password }

		store_credentials = database.store_operator_credentials(credentials_detils)

		profile_data = {"id":str(input_data['id']),"phone_number":str(input_json['phone_number']),"user_name":(input_json['user_name']).lower(),"user_type":(input_json['user_type']).lower()}

		try:

			input_data2 = {"id":str(uuid.uuid4()), "created_at":current_time, "modified_at":current_time,"operator_profile_id":input_data['id'], "device_details":input_json['device_details'], "device_address":input_json['device_address'], "device_brand":input_json['device_brand'],"site_name":input_json['site_name'],"is_active":True}

			if database.check_operator_sitedetails(input_data['id'])==0:
				create_site_details=database.create_operator_sitedetails(input_data2)

		except Exception as e:
			print("ee:",e)
			pass

		return jsonify({'success' : 1, 'message' : profile_data})

	except Exception as e:
		print("e4:",e)
		return jsonify({"success":0,"message":"unable to create"})


#create_operator_profile
@service_url.route("/create/operator/profile/trail", methods=['POST'])
# @account
def create_operator_profile_trail():
	try:
		input_json = request.get_json(force=True)
		current_time = datetime.now()
		# {"demographics":input_json['demographics'],"credentials":credentials_detils,"sitedetails":input_data2}

		if 'phone_number' not in input_json['demographics']:
			print("miss")
			return jsonify({'success' : 0, 'message' : 'phone_number is missing'})
		
		if 'user_name' not in input_json['demographics']:
			return jsonify({'success' : 0, 'message' : 'user_name is missing'})
		
		if database.check_operator_demographics((input_json['demographics']['user_name']).lower(),None) ==1:
			return jsonify({'success' : 0, 'message' : 'user_name already exist'})

		try:
			input_json['demographics']['user_type']
		except:
			input_json['demographics']['user_type'] = 'operator'

		input_data={"id":input_json['demographics']['id'], "created_at":current_time, "modified_at":current_time, "first_name": input_json['demographics']['first_name'],"last_name": input_json['demographics']['last_name'],"user_name": (input_json['demographics']['user_name']).lower(), "phone_number": input_json['demographics']['phone_number'],"email": input_json['demographics']['email'], "avatar": input_json['demographics']['avatar'], "department": input_json['demographics']['department'], "gender":(input_json['demographics']['gender']).lower(),"dob":input_json['demographics']['dob'],"is_active":True,"user_type":(input_json['demographics']['user_type']).lower()}

		create_profile=database.create_operator_demographics(input_data)

		# password=encode_md5(input_json['credentials']['password'])
		password=input_json['credentials']['password']

		credentials_detils={"id":input_json['credentials']['id'], "created_at":current_time, "modified_at":current_time, "operator_profile_id":input_data['id'], "user_name":(input_json['demographics']['user_name']).lower(), "password":password }

		store_credentials = database.store_operator_credentials(credentials_detils)

		profile_data = {"id":str(input_data['id']),"phone_number":str(input_json['demographics']['phone_number']),"user_name":(input_json['demographics']['user_name']).lower(),"user_type":(input_json['demographics']['user_type']).lower()}

		try:

			input_data2 = {"id":input_json['sitedetails']['id'], "created_at":current_time, "modified_at":current_time,"operator_profile_id":input_data['id'], "device_details":input_json['sitedetails']['device_details'], "device_address":input_json['sitedetails']['device_address'], "device_brand":input_json['sitedetails']['device_brand'],"site_name":input_json['sitedetails']['site_name'],"is_active":True}

			if database.check_operator_sitedetails(input_data['id'])==0:
				create_site_details=database.create_operator_sitedetails(input_data2)

		except Exception as e:
			print("ee:",e)
			pass

		return jsonify({'success' : 1, 'message' : profile_data})

	except Exception as e:
		print("e4:",e)
		return jsonify({"success":0,"message":"unable to create"})

#convert str password into md5 encode
def encode_md5(password):
    try:
        md5_hash = hashlib.md5()
        md5_hash.update(str(password).encode('utf-8'))
        md5_password = md5_hash.hexdigest()
        return md5_password
    except Exception as e:
        return 0

#get_operator_profile
@service_url.route("/get/operator/profile", methods=['GET'])
@account
def get_operator_profile():
	try:
		user_name=request.args.get('user_name',None)
		phone_number=request.args.get('phone_number',None)
		get_profile=database.get_operator_demographics(user_name.lower(),phone_number)

		try:
			get_calibration=database.get_operator_sitedetails(get_profile[0]['id'])
			get_profile[0].update({"device_details":get_calibration[0]['device_details'],"device_address":get_calibration[0]['device_address'],"device_brand":get_calibration[0]['device_brand'],"site_name":get_calibration[0]['site_name']})
		except Exception as e:
			print("ee:",e)
			pass

		return jsonify({"success":1,"message":get_profile})
	except Exception as e:
		print("e5:",e)
		return jsonify({"success":0,"message":"unable to get"})

#update_operator_profile
@service_url.route("/update/operator/profile", methods=['POST'])
@account
def update_operator_profile():
	try:
		input_json = request.get_json(force=True)
		current_time = datetime.now()

		input_data={"id":input_json['id'], "modified_at":current_time, "first_name": input_json['first_name'],"last_name": input_json['last_name'],"user_name":(input_json['old_user_name']).lower(), "phone_number": input_json['phone_number'],"email": input_json['email'], "avatar": input_json['avatar'], "department": input_json['department'], "gender":(input_json['gender']).lower(),"dob":input_json['dob'],"user_type":(input_json['user_type']).lower()}

		update_data=database.update_operator_demographics(input_data)

		try:

			input_data2={"modified_at":current_time,"operator_profile_id":input_data['id'], "device_details":input_json['device_details'], "device_address":input_json['device_address'], "device_brand":input_json['device_brand'],"site_name":input_json['site_name']}

			update_sitedata=database.update_operator_sitedetails(input_data2)
		except Exception as e:
			print("ee:",e)
			pass

		try:
			current_time = datetime.now()
			if int(database.check_operator_demographics((input_json['old_user_name']).lower(),None)) ==0:
				return jsonify({'success' : 0, 'message' : 'old user name not exist'})

			input_data3={"id":input_json['id'], "modified_at":current_time, "new_user_name":(input_json['new_user_name']).lower(),"old_user_name":(input_json['old_user_name']).lower()}

			update_data=database.update_operator_profileusername(input_data3)
			if update_data==0:
				return jsonify({"success":0,"message":"record not exist"})

			update_name=database.update_operator_name(input_data3)
			if update_name==0:
				return jsonify({"success":0,"message":"record not exist"})

		except Exception as e:
			pass

		return jsonify({"success":1,"message":"updated successfully"})
	except Exception as e:
		print("e6:",e)
		return jsonify({"success":0,"message":"unable to update"})



#update_operator_profile
@service_url.route("/update/operator/profile/trail", methods=['POST'])
# @account
def update_operator_profile_trail():
	try:
		input_json = request.get_json(force=True)
		current_time = datetime.now()

		input_data={"id":input_json['demographics']['id'], "modified_at":current_time, "first_name": input_json['demographics']['first_name'],"last_name": input_json['demographics']['last_name'],"user_name":(input_json['profile']['old_user_name']).lower(), "phone_number": input_json['demographics']['phone_number'],"email": input_json['demographics']['email'], "avatar": input_json['demographics']['avatar'], "department": input_json['demographics']['department'], "gender":(input_json['demographics']['gender']).lower(),"dob":input_json['demographics']['dob'],"user_type":(input_json['demographics']['user_type']).lower()}

		update_data=database.update_operator_demographics(input_data)

		try:

			input_data2={"modified_at":current_time,"operator_profile_id":input_data['id'], "device_details":input_json['sitedetails']['device_details'], "device_address":input_json['sitedetails']['device_address'], "device_brand":input_json['sitedetails']['device_brand'],"site_name":input_json['sitedetails']['site_name']}

			update_sitedata=database.update_operator_sitedetails(input_data2)
		except Exception as e:
			print("ee:",e)
			pass

		try:
			current_time = datetime.now()
			if int(database.check_operator_demographics((input_json['profile']['old_user_name']).lower(),None)) ==0:
				return jsonify({'success' : 0, 'message' : 'old user name not exist'})

			input_data3={"id":input_json['profile']['id'], "modified_at":current_time, "new_user_name":(input_json['profile']['new_user_name']).lower(),"old_user_name":(input_json['profile']['old_user_name']).lower()}

			update_data=database.update_operator_profileusername(input_data3)
			if update_data==0:
				return jsonify({"success":0,"message":"record not exist"})

			update_name=database.update_operator_name(input_data3)
			if update_name==0:
				return jsonify({"success":0,"message":"record not exist"})

		except Exception as e:
			pass

		return jsonify({"success":1,"message":"updated successfully"})
	except Exception as e:
		print("e6:",e)
		return jsonify({"success":0,"message":"unable to update"})

#update operator site details
@service_url.route("/update/operator/site/details", methods=['POST'])
@account
def update_operator_site_details():
	try:
		input_json = request.get_json(force=True)
		current_time = datetime.now()

		input_data={"modified_at":current_time,"operator_profile_id":input_json['operator_id'], "device_details":input_json['device_details'], "device_address":input_json['device_address'], "device_brand":input_json['device_brand'],"site_name":input_json['site_name']}

		update_site=database.update_operator_sitedetails(input_data)

		return jsonify({"success":1,"message":"updated successfully"})
	except Exception as e:
		print("e5:",e)
		return jsonify({"success":0,"message":"unable to get"})


#update operator site details
@service_url.route("/update/operator/site/details/trail", methods=['POST'])
# @account
def update_operator_site_details_taril():
	try:
		input_json = request.get_json(force=True)
		current_time = datetime.now()

		print("input_json:",input_json)

		input_data={"modified_at":current_time,"operator_profile_id":input_json['operator_profile_id'], "device_details":input_json['device_details'], "device_address":input_json['device_address'], "device_brand":input_json['device_brand'],"site_name":input_json['site_name']}

		update_site=database.update_operator_sitedetails(input_data)

		return jsonify({"success":1,"message":"updated successfully"})
	except Exception as e:
		print("e5:",e)
		return jsonify({"success":0,"message":"unable to get"})


#update operator site details
@service_url.route("/update/patient/site/details", methods=['POST'])
@account
def update_patient_site_details():
	try:
		input_json = request.get_json(force=True)
		current_time = datetime.now()

		input_data={"modified_at":current_time,"patient_profile_id":input_json['patient_id'],"operator_name":input_json['operator_name'], "device_details":input_json['device_details'], "device_address":input_json['device_address'], "device_brand":input_json['device_brand'],"site_name":input_json['site_name']}

		update_site=database.update_patient_sitedetails(input_data)

		return jsonify({"success":1,"message":"updated successfully"})
	except Exception as e:
		print("e5:",e)
		return jsonify({"success":0,"message":"unable to get"})


#update_operator_profile
@service_url.route("/update/operator/username", methods=['POST'])
@account
def update_operator_username():
	try:
		input_json = request.get_json(force=True)
		current_time = datetime.now()

		if int(database.check_operator_demographics((input_json['old_user_name']).lower(),None)) ==0:
			return jsonify({'success' : 0, 'message' : 'user not exist'})

		input_data={"id":input_json['id'], "modified_at":current_time, "new_user_name":(input_json['new_user_name']).lower(),"old_user_name":(input_json['old_user_name']).lower()}

		update_data=database.update_operator_profileusername(input_data)
		if update_data==0:
			return jsonify({"success":0,"message":"record not exist"})

		update_name=database.update_operator_name(input_data)
		if update_name==0:
			return jsonify({"success":0,"message":"record not exist"})

		return jsonify({"success":1,"message":"updated successfully"})
	except Exception as e:
		print("e7:",e)
		return jsonify({"success":0,"message":"unable to update"})


#update_operator_profile
@service_url.route("/update/operator/username/trail", methods=['POST'])
# @account
def update_operator_username_trail():
	try:
		input_json = request.get_json(force=True)
		current_time = datetime.now()

		if int(database.check_operator_demographics((input_json['old_user_name']).lower(),None)) ==0:
			return jsonify({'success' : 0, 'message' : 'user not exist'})

		input_data={"id":input_json['id'], "modified_at":current_time, "new_user_name":(input_json['new_user_name']).lower(),"old_user_name":(input_json['old_user_name']).lower()}

		update_data=database.update_operator_profileusername(input_data)
		if update_data==0:
			return jsonify({"success":0,"message":"record not exist"})

		update_name=database.update_operator_name(input_data)
		if update_name==0:
			return jsonify({"success":0,"message":"record not exist"})

		return jsonify({"success":1,"message":"updated successfully"})
	except Exception as e:
		print("e7:",e)
		return jsonify({"success":0,"message":"unable to update"})


#validate_operator_profile
@service_url.route("/validate/operator/profile", methods=['POST'])
@account
def validate_operator_profile():
	try:
		input_json = request.get_json(force=True)

		phone_number = None
		if int(database.check_operator_demographics((input_json['user_name']).lower(),phone_number)) ==0:
			return jsonify({'success' : 0, 'message' : 'user not exist'})

		password=encode_md5(input_json['password'])
		if int(database.validate_operator_credentials((input_json['user_name']).lower(),password)) ==0:
			return jsonify({'success' : 0, 'message' : 'invalid credentials'})

		return jsonify({"success":1,"message":"validated successfully"})
	except Exception as e:
		print("e8:",e)
		return jsonify({"success":0,"message":"unable to validate"})

#login_operator_profile
@service_url.route("/login/operator/profile", methods=['POST'])
@account
def login_operator_profile():
	try:
		input_json = request.get_json(force=True)
		current_time = datetime.now()

		phone_number = None
		if int(database.check_operator_demographics((input_json['user_name']).lower(),phone_number)) ==0:
			return jsonify({'success' : 0, 'message' : 'user not exist'})

		password=encode_md5(input_json['password'])
		if int(database.validate_operator_credentials((input_json['user_name']).lower(),password)) ==0:
			return jsonify({'success' : 0, 'message' : 'invalid credentials'})

		get_profile=database.get_operator_demographics((input_json['user_name']).lower(),phone_number)

		input_data={"id":str(uuid.uuid4()),"created_at":current_time,"modified_at":current_time,"login_time":str(current_time.time()),"login_date":str(current_time.date()),"operator_profile_id":get_profile[0]['id'],"user_name":(input_json['user_name']).lower(),"ip_address":input_json['ip_address'],"device_details":input_json['device_details'],"latitude":input_json['latitude'],"longitude":input_json['longitude'],"is_activte":True}

		login_log = database.save_operator_login_details(input_data)

		try:
			get_site_data = database.get_operator_sitedetails(get_profile[0]['id'])

			result = {"first_name": get_profile[0]['first_name'],"last_name": get_profile[0]['last_name'],"user_name":(get_profile[0]['user_name']).lower(), "phone_number": get_profile[0]['phone_number'],"email": get_profile[0]['email'], "avatar": get_profile[0]['avatar'], "department": get_profile[0]['department'], "gender":(get_profile[0]['gender']).lower(),"dob":get_profile[0]['dob']}

			site_data={"device_details":get_site_data[0]['device_details'], "device_address":get_site_data[0]['device_address'], "device_brand":get_site_data[0]['device_brand'],"site_name":get_site_data[0]['site_name']}

			result.update(site_data)
		except Exception as e:
			print("e:",e)
			result={}

		return jsonify({"success":1,"message":"loggedin successfully","data":result})
	except Exception as e:
		print("e9:",e)
		return jsonify({"success":0,"message":"unable to login","data":{}})



#login_operator_profile
@service_url.route("/login/operator/profile/trail", methods=['POST'])
# @account
def login_operator_profile_trail():
	try:
		input_json = request.get_json(force=True)
		current_time = datetime.now()

		phone_number = None
		if int(database.check_operator_demographics((input_json['demographics']['user_name']).lower(),phone_number)) ==0:
			return jsonify({'success' : 0, 'message' : 'user not exist'})

		# password=encode_md5(input_json['password'])
		password = input_json['demographics']['password']

		if int(database.validate_operator_credentials((input_json['demographics']['user_name']).lower(),password)) ==0:
			return jsonify({'success' : 0, 'message' : 'invalid credentials'})

		get_profile=database.get_operator_demographics((input_json['demographics']['user_name']).lower(),phone_number)

		input_data={"id":input_json['login_details']['id'],"created_at":current_time,"modified_at":current_time,"login_time":str(current_time.time()),"login_date":str(current_time.date()),"operator_profile_id":get_profile[0]['id'],"user_name":(input_json['demographics']['user_name']).lower(),"ip_address":input_json['login_details']['ip_address'],"device_details":input_json['login_details']['device_details'],"latitude":input_json['login_details']['latitude'],"longitude":input_json['login_details']['longitude'],"is_activte":True}

		login_log = database.save_operator_login_details(input_data)

		try:
			get_site_data = database.get_operator_sitedetails(get_profile[0]['id'])
			result = {"first_name": get_profile[0]['first_name'],"last_name": get_profile[0]['last_name'],"user_name":(get_profile[0]['user_name']).lower(), "phone_number": get_profile[0]['phone_number'],"email": get_profile[0]['email'], "avatar": get_profile[0]['avatar'], "department": get_profile[0]['department'], "gender":(get_profile[0]['gender']).lower(),"dob":get_profile[0]['dob']}

			site_data={"device_details":get_site_data[0]['device_details'], "device_address":get_site_data[0]['device_address'], "device_brand":get_site_data[0]['device_brand'],"site_name":get_site_data[0]['site_name']}

			result.update(site_data)
		except Exception as e:
			print("e:",e)
			result={}

		return jsonify({"success":1,"message":"loggedin successfully","data":result})
	except Exception as e:
		print("e9:",e)
		return jsonify({"success":0,"message":"unable to login","data":{}})

#create_patient_ calibration
@service_url.route("/create/patient/calibration", methods=['POST'])
@account
def create_patient_calibration():
	try:
		input_json = request.get_json(force=True)
		if 'uhid' not in input_json:
			return jsonify({'success' : 0, 'message' : 'uhid is missing'})

		uhid = input_json['uhid']
		# uhid =encrypt_raw_data(input_json['uhid']) #uhid encryption

		check_profile=database.check_patient_demographics(uhid,None)

		if check_profile == 1:
			get_profile=database.get_patient_demographics(uhid,None,None,None)

			if database.check_patient_calibration(uhid)==1:
				print("here1")
				return jsonify({"success":1,"message":"already created"})


			# get_data = database.get_calibrationprotocol(0,None,input_json['calibration_protocol_id'])
			# calibration_list=get_data[0]['calibration']

			calibration_list=[
			{"patient_profile_id":get_profile[0]['id'], "posture":"sitting", "activity":"induced", "calibration_name":"Calibration 1"},
			{"patient_profile_id":get_profile[0]['id'], "posture":"sitting", "activity":"rest", "calibration_name":"Calibration 2"},
			{"patient_profile_id":get_profile[0]['id'], "posture":"supine", "activity":"induced", "calibration_name":"Calibration 3"},
			{"patient_profile_id":get_profile[0]['id'], "posture":"supine", "activity":"rest", "calibration_name":"Calibration 4"}]

			for i in calibration_list:
				current_data={"id":str(uuid.uuid4()),"created_at":datetime.now(), "modified_at":datetime.now(),"uhid":input_json['uhid'], "bp1":None, "bp1_sys":None , "bp1_dia":None ,"bp1_measured_date":None, "bp2":None, "bp2_sys":None, "bp2_dia":None ,"bp2_measured_date":None,"calibration_status":False, "measured_date":None, "ppg1_file":"","ppg2_file":"", "is_active":True,"patient_profile_id":get_profile[0]['id']}
				current_data.update(i)
				create_data=database.create_patient_calibration_record(current_data)

			return jsonify({"success":1,"message":"created successfully"})
		else:
			return jsonify({"success":0,"message":"profile not exist for this uhid"})

	except Exception as e:
		print("e1:",e)
		return jsonify({"success":0,"message":"unable to create"})


#update_patient_ calibration
@service_url.route("/update/patient/calibration", methods=['POST'])
@account
def update_patient_calibration():
	try:
		input_json = request.get_json(force=True)
		if 'uhid' not in input_json:
			return jsonify({'success' : 0, 'message' : 'uhid is missing'})

		current_time = datetime.now()

		uhid = input_json['uhid']
		# uhid =encrypt_raw_data(input_json['uhid']) #uhid encryption

		check_profile=database.check_patient_demographics(uhid,None)

		if check_profile == 1:
			get_profile=database.get_patient_demographics(uhid,None,None,None)

			check_data=database.check_patient_calibration_record(input_json)

			if check_data==1:

				input_data={"modified_at":current_time,"uhid":input_json['uhid'], "patient_profile_id":get_profile[0]['id'], "measured_date":input_json['measured_date'],"bp1":input_json['bp1'], "bp1_sys":input_json['bp1_sys'], "bp1_dia":input_json['bp1_dia'], "bp1_measured_date":input_json['bp1_measured_date'],"bp2":input_json['bp2'], "bp2_sys":input_json['bp2_sys'], "bp2_dia":input_json['bp2_dia'], "bp2_measured_date":input_json['bp2_measured_date'], "posture":(input_json['posture']).lower(), "activity":(input_json['activity']).lower(), "ppg1_file":input_json['ppg1_file'], "ppg2_file":input_json['ppg2_file'], "calibration_status":True}

				update_data=database.update_patient_calibration_record(input_data)

				if update_data == 1:
					return jsonify({"success":1,"message":"updated successfully"})
				else:
					return jsonify({"success":1,"message":"calibration record not found"})

			else:
				return jsonify({"success":0,"message":"calibration not found"})

		else:
			return jsonify({"success":0,"message":"profile not exist for this uhid"})

	except Exception as e:
		print("e1:",e)
		return jsonify({"success":0,"message":"unable to update"})

#get_patient calibration 
@service_url.route("/get/patient/calibration", methods=['GET'])
@account
def get_patient_calibration():
	try:
		uhid=request.args.get('uhid',None)
		get_calibration=getpatient_calibration(uhid)
		return jsonify({"success":1,"message":get_calibration})
	except Exception as e:
		print("e5:",e)
		return jsonify({"success":0,"message":"unable to get"})

#get_patient calibration 
def getpatient_calibration(uhid):
	try:
		get_calibration=database.get_patient_calibration_record(uhid)
		calibration_count=0
		for i in get_calibration:
			if i['calibration_status']==True:
				calibration_count+=1
		if calibration_count == len(get_calibration):
			get_calibration[0]['calibration_overall_status']=True
		else:
			get_calibration[0]['calibration_overall_status']=False

		return get_calibration
	except Exception as e:
		print("e5:",e)
		return []


#create_patient_ vitals
@service_url.route("/create/patient/vitals", methods=['POST'])
@account
def create_patient_vitals():
	try:
		input_json = request.get_json(force=True)
		if 'uhid' not in input_json:
			return jsonify({'success' : 0, 'message' : 'uhid is missing'})

		uhid = input_json['uhid']
		# uhid =encrypt_raw_data(input_json['uhid']) #uhid encryption
		check_profile=database.check_patient_demographics(uhid,None)

		if check_profile == 1:
			get_profile=database.get_patient_demographics(uhid,None,None,None)

			if 'respiratory_rate' not in input_json:
				input_json['respiratory_rate']=""

			if 'wrist_size' not in input_json:
				input_json['wrist_size']=""

			if 'bp_dia2' not in input_json:
				input_json['bp_dia2']=""

			if 'bp_sys2' not in input_json:
				input_json['bp_sys2']=""

			if 'bp2' not in input_json:
				input_json['bp2']=""

			current_data={"id":str(uuid.uuid4()), "created_at":datetime.now(), "modified_at":datetime.now(), "uhid":input_json['uhid'],"patient_profile_id":get_profile[0]['id'], "bp":input_json['bp'], "bp_sys":input_json['bp_sys'], "bp_dia":input_json['bp_dia'], "heart_rate":input_json['heart_rate'], "temperature":input_json['temperature'],"weight":input_json['weight'],"height":input_json['height'],"is_active":True,"respiratory_rate":input_json['respiratory_rate'],"wrist_size":input_json['wrist_size'],"bp_dia2":input_json['bp_dia2'],"bp_sys2":input_json['bp_sys2'],"bp2":input_json['bp2']}

			create_data=database.create_patientvitals(current_data)

			try:
				current_data['created_at']=str(current_data['created_at'])
				current_data['modified_at']=str(current_data['modified_at'])

				del(current_data['_id'])
				url = PPG_COMPUTE_SERVER+'/create/patient/vitals'
				headers = {
				'Content-Type': 'application/json'
				}
				response = requests.post(url, data=json.dumps(current_data))
				content = ((response.content).decode("utf-8"))
				print("content:",content)
			except Exception as e:
				print("vital ee:",e)

			return jsonify({"success":1,"message":"created successfully"})
		else:
			return jsonify({"success":0,"message":"profile not exist for this uhid"})

	except Exception as e:
		print("e1:",e)
		return jsonify({"success":0,"message":"unable to create"})

#update_patient_ vitals
@service_url.route("/update/patient/vitals", methods=['POST'])
@account
def update_patient_vitals():
	try:
		input_json = request.get_json(force=True)
		if 'uhid' not in input_json:
			return jsonify({'success' : 0, 'message' : 'uhid is missing'})

		if 'id' not in input_json:
			return jsonify({'success' : 0, 'message' : 'id is missing'})

		current_time = datetime.now()

		uhid = input_json['uhid']
		# uhid =encrypt_raw_data(input_json['uhid']) #uhid encryption
		check_profile=database.check_patient_demographics(uhid,None)

		if check_profile == 1:
			get_profile=database.get_patient_demographics(uhid,None,None,None)

			check_data=database.check_patient_vitals(input_json['uhid'])

			if check_data==1:

				if 'respiratory_rate' not in input_json:
					input_json['respiratory_rate']=""

				if 'wrist_size' not in input_json:
					input_json['wrist_size']=""

				if 'bp_dia2' not in input_json:
					input_json['bp_dia2']=""

				if 'bp_sys2' not in input_json:
					input_json['bp_sys2']=""

				if 'bp2' not in input_json:
					input_json['bp2']=""

				input_data={"id":input_json['id'], "modified_at":datetime.now(),"uhid":input_json['uhid'], "bp":input_json['bp'], "bp_sys":input_json['bp_sys'], "bp_dia":input_json['bp_dia'], "heart_rate":input_json['heart_rate'], "temperature":input_json['temperature'],"weight":input_json['weight'],"height":input_json['height'],"respiratory_rate":input_json['respiratory_rate'],"wrist_size":input_json['wrist_size'],"bp_dia2":input_json['bp_dia2'],"bp_sys2":input_json['bp_sys2'],"bp2":input_json['bp2']}

				update_data=database.update_patient_vitals(input_data)
				
			try:
				input_data['modified_at']=str(input_data['modified_at'])
				url = PPG_COMPUTE_SERVER+'/update/patient/vitals'
				headers = {
				'Content-Type': 'application/json'
				}
				response = requests.post(url, data=json.dumps(input_data))
				content = ((response.content).decode("utf-8"))
			except Exception as e:
				print("ee:",e)

				if update_data == 1:
					return jsonify({"success":1,"message":"updated successfully"})
				else:
					return jsonify({"success":1,"message":"vitals record not found"})

			else:
				return jsonify({"success":0,"message":"vitals not found"})

		else:
			return jsonify({"success":0,"message":"profile not exist for this uhid"})

	except Exception as e:
		print("e1:",e)
		return jsonify({"success":0,"message":"unable to update"})

#create_patient_ measurement
@service_url.route("/create/patient/measurement", methods=['POST'])
@account
def create_patient_measurement():
	try:
		input_json = request.get_json(force=True)
		print("measurement input_json:",input_json)
		if 'uhid' not in input_json:
			return jsonify({'success' : 0, 'message' : 'uhid is missing'})

		uhid = input_json['uhid']
		# uhid =encrypt_raw_data(input_json['uhid']) #uhid encryption
		check_profile=database.check_patient_demographics(uhid,None)

		if check_profile == 1:
			get_profile=database.get_patient_demographics(uhid,None,None,None)

			try:
				if "corrected_bp" not in input_json:
					input_json['corrected_bp']=None
			except:
				input_json['corrected_bp']=None

			if "rawledfile" not in input_json:
				input_json['rawledfile']=''

			if "clibbpsys" not in input_json:
				input_json['clibbpsys']="",
				
			if "clibbpdia" not in input_json:
				input_json['clibbpdia']=""

			if "clib_jsonfile" not in input_json:
				input_json['clib_jsonfile']=""

			if "clib_ppgfile" not in input_json:
				input_json['clib_ppgfile']=""

			if "devicedetails" not in input_json:
				input_json['devicedetails']=""

			if "stitchflag" not in input_json:
				input_json['stitchflag']=""

			if "questions" not in input_json:
				input_json['questions']=[]

			if "recordingstarttime" not in input_json:
				input_json['recordingstarttime']=""

			if "recordingendtime" not in input_json:
				input_json['recordingendtime']=""

			current_data={"id":str(uuid.uuid4()), "created_at":datetime.now(), "modified_at":datetime.now(), "uhid":input_json['uhid'],"patient_profile_id":get_profile[0]['id'], "bp":input_json['bp'], "bp_sys":input_json['bp_sys'], "bp_dia":input_json['bp_dia'], "bp_measured_date":input_json['bp_measured_date'], "measured_date":input_json['measured_date'], "ppg_file":input_json['ppg_file'], "posture":input_json['posture'], "activity":input_json['activity'], "heart_rate":input_json['heart_rate'], "temperature":input_json['temperature'], "is_active":True,"refbp":input_json['refbp'],"corrected_bp":input_json['corrected_bp'],"gtbp":input_json['gtbp'],"estimated_bp":input_json['estimated_bp'],
			"sqstatus": input_json['sqstatus'],
			"refbpsys": input_json['refbpsys'],
			"refbpdia": input_json['refbpdia'],
			"refbppr": input_json['refbppr'],
			"refgender": input_json['refgender'],
			"refmodel": input_json['refmodel'],
			"refmsamplingf": input_json['refmsamplingf'],
			"estimatedres": input_json['estimatedres'],
			"visitid": input_json['visitid'],
			"calibration":input_json['calibration'],
			"healthstatus":input_json['healthstatus'],
			"clibbpsys":input_json['clibbpsys'],
			"clibbpdia":input_json['clibbpdia'],
			"clib_jsonfile":input_json['clib_jsonfile'],
			"clib_ppgfile":input_json['clib_ppgfile'],
			"devicedetails":input_json['devicedetails'],
			"stitchflag":input_json['stitchflag'],
			"questions":input_json['questions'],
			"recordingstarttime":input_json['recordingstarttime'],
			"recordingduration":input_json['recordingduration'],
			"recordingendtime":input_json['recordingendtime'],
			"rawledfile":input_json['rawledfile']
			}

			create_data=database.create_patient_measurement(current_data)


			try:
				current_data['created_at']=str(current_data['created_at'])
				current_data['modified_at']=str(current_data['modified_at'])

				del(current_data['_id'])
				url = PPG_COMPUTE_SERVER+'/create/patient/measurement'
				headers = {
				'Content-Type': 'application/json'
				}
				response = requests.post(url, data=json.dumps(current_data))
				content = ((response.content).decode("utf-8"))
				print("content:",content)
			except Exception as e:
				print("vital ee:",e)

			try:
				save_summery = execution_summary_report_calculation(input_json['uhid'])		
				print("save_summery:",save_summery)
			except Exception as e:
				print("ee:",e)

			return jsonify({"success":1,"message":"created successfully"})
		else:
			return jsonify({"success":0,"message":"profile not exist for this uhid"})

	except Exception as e:
		print("e1:",e)
		return jsonify({"success":0,"message":"unable to create"})


#get_patient calibration 
@service_url.route("/get/patient/measurement", methods=['GET'])
@account
def get_patient_measurement():
	try:
		uhid=request.args.get('uhid',None)
		get_calibration=getpatient_measurement(uhid)
		try:
			if len(get_calibration)!=0:
				for i in get_calibration:
					if 'questions' not in i:
						i['questions']=[]
		except:
			pass
		get_calibration.sort(key=lambda x: x['created_at'], reverse=True)
		return jsonify({"success":1,"message":get_calibration})
	except Exception as e:
		print("e5:",e)
		return jsonify({"success":0,"message":"unable to get"})

#get_patient calibration 
def getpatient_measurement(uhid):
	try:
		get_calibration=database.get_patient_measurement(uhid)
		return get_calibration
	except Exception as e:
		print("e5:",e)
		return []

#update_patient_ calibration
@service_url.route("/update/patient/measurement", methods=['POST'])
@account
def update_patient_measurement():
	try:
		input_json = request.get_json(force=True)
		if 'uhid' not in input_json:
			return jsonify({'success' : 0, 'message' : 'uhid is missing'})

		if 'id' not in input_json:
			return jsonify({'success' : 0, 'message' : 'id is missing'})

		current_time = datetime.now()

		uhid = input_json['uhid']
		# uhid =encrypt_raw_data(input_json['uhid']) #uhid encryption

		check_profile=database.check_patient_demographics(uhid,None)

		if check_profile == 1:
			get_profile=database.get_patient_demographics(uhid,None,None,None)

			check_data=database.check_patient_measurement(uhid)

			if check_data==1:

				try:
					if "corrected_bp" not in input_json:
						input_json['corrected_bp']=None
				except:
					input_json['corrected_bp']=None

				if "rawledfile" not in input_json:
					input_json['rawledfile']=''

				if "clibbpsys" not in input_json:
					input_json['clibbpsys']="",
				
				if "clibbpdia" not in input_json:
					input_json['clibbpdia']=""

				if "clib_jsonfile" not in input_json:
					input_json['clib_jsonfile']=""

				if "clib_ppgfile" not in input_json:
					input_json['clib_ppgfile']=""

				if "devicedetails" not in input_json:
					input_json['devicedetails']=""

				if "questions" not in input_json:
					input_json['questions']=[]

				if "recordingstarttime" not in input_json:
					input_json['recordingstarttime']=""

				if "recordingduration" not in input_json:
					input_json['recordingduration']=""

				if "recordingendtime" not in input_json:
					input_json['recordingendtime']=""

				input_data={"id":input_json['id'], "modified_at":datetime.now(),"uhid":input_json['uhid'], "bp":input_json['bp'], "bp_sys":input_json['bp_sys'] , "bp_dia":input_json['bp_dia'] ,"bp_measured_date":input_json['bp_measured_date'], "measured_date":input_json['measured_date'], "ppg_file":input_json['ppg_file'],"posture":input_json['posture'], "activity":input_json['activity'], "heart_rate":input_json['heart_rate'], "temperature":input_json['temperature'],"refbp":input_json['refbp'],"corrected_bp":input_json['corrected_bp'],"gtbp":input_json['gtbp'],"estimated_bp":input_json['estimated_bp'],
			"sqstatus": input_json['sqstatus'],
			"refbpsys": input_json['refbpsys'],
			"refbpdia": input_json['refbpdia'],
			"refbppr": input_json['refbppr'],
			"refgender": input_json['refgender'],
			"refmodel": input_json['refmodel'],
			"refmsamplingf": input_json['refmsamplingf'],
			"estimatedres": input_json['estimatedres'],
			"visitid": input_json['visitid'],
			"calibration":input_json['calibration'],
			"healthstatus":input_json['healthstatus'],
			"clibbpsys":input_json['clibbpsys'],
			"clibbpdia":input_json['clibbpdia'],
			"clib_jsonfile":input_json['clib_jsonfile'],
			"clib_ppgfile":input_json['clib_ppgfile'],
			"devicedetails":input_json['devicedetails'],
			"stitchflag":input_json['stitchflag'],
			"questions":input_json['questions'],
			"recordingstarttime":input_json['recordingstarttime'],
			"recordingendtime":input_json['recordingendtime'],
			"recordingduration":input_json['recordingduration'],
			"rawledfile":input_json['rawledfile']
			}

				update_data=database.update_patient_measurement(input_data)

				
				try:
					input_data['created_at']=str(input_data['created_at'])
					input_data['modified_at']=str(input_data['modified_at'])

					if '_id' in input_data:
						del(input_data['_id'])

					url = PPG_COMPUTE_SERVER+'/update/patient/measurement'
					headers = {
					'Content-Type': 'application/json'
					}
					response = requests.post(url, data=json.dumps(input_data))
					content = ((response.content).decode("utf-8"))
					print("content:",content)
				except Exception as e:
					print("vital ee:",e)

				if update_data == 1:
					return jsonify({"success":1,"message":"updated successfully"})
				else:
					return jsonify({"success":1,"message":"measurement record not found"})

			else:
				return jsonify({"success":0,"message":"measurement not found"})

		else:
			return jsonify({"success":0,"message":"profile not exist for this uhid"})

	except Exception as e:
		print("e1:",e)
		return jsonify({"success":0,"message":"unable to update"})



#create_patient_ profile based measurement
@service_url.route("/create/patient/profile/measurement", methods=['POST'])
@account
def create_patient_profile_measurement():
	try:
		input_json = request.get_json(force=True)
		if 'uhid' not in input_json:
			return jsonify({'success' : 0, 'message' : 'uhid is missing'})

		uhid = input_json['uhid']
		# uhid =encrypt_raw_data(input_json['uhid']) #uhid encryption

		check_profile=database.check_patient_demographics(uhid,None)

		if check_profile == 1:
			get_profile=database.get_patient_demographics(uhid,None,None,None)

			current_data={"id":str(uuid.uuid4()), "created_at":datetime.now(), "modified_at":datetime.now(), "uhid":input_json['uhid'],"patient_profile_id":get_profile[0]['id'], "bp":input_json['bp'], "bp_sys":input_json['bp_sys'], "bp_dia":input_json['bp_dia'], "bp_measured_date":input_json['bp_measured_date'], "measured_date":input_json['measured_date'], "ppg_file":input_json['ppg_file'], "posture":input_json['posture'], "activity":input_json['activity'], "heart_rate":input_json['heart_rate'], "temperature":input_json['temperature'], "is_active":True}

			create_data=database.create_patient_profile_measurement(current_data)

			return jsonify({"success":1,"message":"created successfully"})
		else:
			return jsonify({"success":0,"message":"profile not exist for this uhid"})

	except Exception as e:
		print("e1:",e)
		return jsonify({"success":0,"message":"unable to create"})


#get_patient profile based measurement 
@service_url.route("/get/patient/profile/measurement", methods=['GET'])
@account
def get_patient_profile_measurement():
	try:
		uhid=request.args.get('uhid',None)
		get_calibration=getpatient_profile_measurement(uhid)
		return jsonify({"success":1,"message":get_calibration})
	except Exception as e:
		print("e5:",e)
		return jsonify({"success":0,"message":"unable to get"})

#get_patient profile based  measurement
def getpatient_profile_measurement(uhid):
	try:
		get_calibration=database.get_patient_profile_measurement(uhid)
		return get_calibration
	except Exception as e:
		print("e5:",e)
		return []

#update_patient_ profile based  mesaurement
@service_url.route("/update/patient/profile/measurement", methods=['POST'])
@account
def update_patient_profile_measurement():
	try:
		input_json = request.get_json(force=True)
		if 'uhid' not in input_json:
			return jsonify({'success' : 0, 'message' : 'uhid is missing'})

		if 'id' not in input_json:
			return jsonify({'success' : 0, 'message' : 'id is missing'})

		current_time = datetime.now()

		uhid = input_json['uhid']
		# uhid =encrypt_raw_data(input_json['uhid']) #uhid encryption

		check_profile=database.check_patient_demographics(uhid,None)

		if check_profile == 1:
			get_profile=database.get_patient_demographics(uhid,None,None,None)

			check_data=database.check_patient_profile_measurement(input_json['uhid'])

			if check_data==1:

				input_data={"id":input_json['id'], "modified_at":datetime.now(),"uhid":input_json['uhid'], "bp":input_json['bp'], "bp_sys":input_json['bp_sys'] , "bp_dia":input_json['bp_dia'] ,"bp_measured_date":input_json['bp_measured_date'], "measured_date":input_json['measured_date'], "ppg_file":input_json['ppg_file'],"posture":input_json['posture'], "activity":input_json['activity'], "heart_rate":input_json['heart_rate'], "temperature":input_json['temperature']}

				update_data=database.update_patient_profile_measurement(input_data)

				if update_data == 1:
					return jsonify({"success":1,"message":"updated successfully"})
				else:
					return jsonify({"success":1,"message":"profile measurement record not found"})

			else:
				return jsonify({"success":0,"message":"profile measurement not found"})

		else:
			return jsonify({"success":0,"message":"profile not exist for this uhid"})

	except Exception as e:
		print("e1:",e)
		return jsonify({"success":0,"message":"unable to update"})


# Generate bearer token for the user
def generate_bearer_token(account_id):
	try:
		secrect_key = secrets.token_hex(16)
		security_data = f"{account_id}--{secrect_key}"
		bin_value=binascii.hexlify(security_data.encode())
		token = base64.b64encode(bin_value).decode()
		return token,secrect_key
	except Exception as e:
		return jsonify({'success' : 0, 'message' : 'invalid token'}), 401

#Decode bearer token for the user
def decode_bearer_token(token_encoded):
	try:
		base64_decoded = base64.b64decode(token_encoded)
		decoded_token = binascii.unhexlify(base64_decoded).decode()
		return decoded_token
	except Exception as e:
		response = jsonify({'success' : 0, 'message' : 'invalid token'})
		response.status_code = 401
		return response

#validate bearer token for the user
def validate_bearer_token(request):
	try:
		breare_token = request.headers.get('Authorization').split(' ')[1] if 'Authorization' in request.headers else None
		decode_bearer = decode_bearer_token(breare_token)
		account_id, secrect_key = decode_bearer.split('--')
		if database.check_bearer_token(account_id,secrect_key) == 1:
			token_details = database.get_bearer_token(account_id,secrect_key)
			expires_at = token_details[0]['expires_at']
			if datetime.now() >= expires_at:

				response = jsonify({'success' : 0, 'message' : 'invalid token'})
				response.status_code = 401
				return response
			
			#store login details
			try:
				timestamp = datetime.now()
				log_data = {
				'user_agent': request.headers.get('User-Agent'),
				'ip_address': request.headers.get('ip_address'),
				'latitude': request.headers.get('latitude'),
				'longitude': request.headers.get('longitude'),
				'content_type': request.headers.get('Content-Type'),
				'method': request.method,
				'endpoint': request.path,  # The URL of the API endpoint being accessed
				'route_name': request.endpoint,  # The function or route name
				'timestamp': timestamp, 
				'user_account': account_id  # Assuming account_id is available
				}
				# print("log_data:",log_data)
				create_log = database.create_api_access_log(log_data)
			except Exception as e:
				pass

		else:
			response = jsonify({'success' : 0, 'message' : 'invalid token'})
			response.status_code = 401
			return response

	except Exception as e:
		response = jsonify({'success' : 0, 'message' : 'invalid token'})
		response.status_code = 401
		return response


#create bearer token for user name and password
@service_url.route("/bearer/session/create", methods=['POST'])
def breare_session_create():
	try:
		input_json = request.get_json(force=True)
		user_name=(input_json['user_name']).lower()

		phone_number = None
		if int(database.check_operator_demographics(user_name,phone_number)) ==0:
			return jsonify({'success' : 0, 'message' : 'user not exist'})

		password=encode_md5(input_json['password'])
		if int(database.validate_operator_credentials(user_name,password)) ==0:
			return jsonify({'success' : 0, 'message' : 'invalid credentials'}), 401

		get_profile=database.get_operator_demographics(user_name,None)

		header_authorization = request.headers.get('Authorization').split(' ')[1] if 'Authorization' in request.headers else None

		if header_authorization == '7731c839-d1a9-449d-97c8-d4fee7140dfb':
			# Generate bearer token
			bearer_token, secrect_key = generate_bearer_token(get_profile[0]['id'])
		else:
			return jsonify({'success' : 0, 'message' : 'invalid token'}), 401

		token_data = {"id":str(uuid.uuid4()), "created_at":datetime.now(), "modified_at":datetime.now(), "secrect_key": secrect_key, "account_id":get_profile[0]['id'],"expires_at":datetime.now()+timedelta(minutes = 5),"bearer_token":str(bearer_token),"is_active":True}

		create_tokens = database.create_bearer_token(token_data)
		return jsonify({"success": 1, "bearer_token": str(bearer_token)})

	except Exception as e:
		print("e8:",e)
		return jsonify({"success":0,"message":"unable to create session"})

# upload ppg csv file
@service_url.route("/upload/ppg/csv/file", methods=['POST'])
def upload_ppg_csv_file():
	try:
		if request.method == 'POST':

			if 'file' not in request.files:
				return jsonify({"success":0,"message":"no file part"})

			file = request.files['file']

			if file.filename == '':
				return jsonify({"success":1,"message":"no selected file"})

			if file:
				# save_path = 'F:/Office Work/Helyxon/Environment/PPG/' + file.filename
				save_path = '/home/PPG-Python/ppg_files/csv/' + file.filename
				
				file.save(save_path)

			file_size = file.tell()
			try:
				url = PPG_COMPUTE_SERVER + "/upload/ppg/csv/file/trail"

				# Open the saved file in binary mode and send it
				with open(save_path, 'rb') as f:
					files = {'file': (file.filename, f, 'application/octet-stream')}
					response = requests.post(url, files=files)
					print("Response:", response.content)
			except Exception as e:
				print("Error:", e)

		return jsonify({"success":1,"message":"file uploaded successfully","filename":str(file.filename)})

	except Exception as e:
		print("ee:",e)
		return jsonify({"success":0,"message":"unable to upload"})

#get uploaded file
@service_url.route('/get/ppg/csv/file', methods=['GET'])
def get_ppg_csv_file():
	try:
		file=request.args.get('file',None)
		# file_path = 'F:/Office Work/Helyxon/Environment/PPG/' + file
		file_path = '/home/PPG-Python/ppg_files/csv/' + file
		return send_file(file_path, as_attachment=True)
	except Exception as e:
		print("ee:", e)
		return jsonify({"success": 0, "message": "unable to get file"})


#get uploaded file
@service_url.route('/get/ppg/csv/file/trail', methods=['GET'])
def get_ppg_csv_file_trail():
	try:
		file=request.args.get('file',None)
		# file_path = 'F:/Office Work/Helyxon/Environment/PPG/' + file
		file_path = '/home/PPG-Python/ppg_files/csv/' + file
		return send_file(file_path, as_attachment=True)
	except Exception as e:
		print("ee:", e)
		return jsonify({"success": 0, "message": "unable to get file"})

#create_patient_ bp using onnx models
@service_url.route("/estimate/patient/bp", methods=['POST'])
@account
def estimate_patient_bp():
	try:
		if request.method == 'POST':

			if 'file' not in request.files:
				return jsonify({"success":0,"message":"no file part"})

			file = request.files['file']

			if file.filename == '':
				return jsonify({"success":1,"message":"no selected file"})
			
			if file:
				# save_path = 'F:/Office Work/Helyxon/Environment/PPG/' + file.filename
				save_path = '/home/PPG-Python/ppg_files/bp_estimation_files/' + file.filename
				file.save(save_path)

			samplingf= int(request.form.get("samplingf"))
			modelselect= str(request.form.get("modelselect"))
			testid, extension = os.path.splitext(file.filename)

			# app_version= request.form.get("app_version",'1.0.2.64')
			# app_version = version.parse(app_version)
			# version_to_check = version.parse('1.0.2.64')

			# Read Reference SBP and DBP, Gender, HR
			try:
				referenceSBP = int(request.form.get("referenceSBP"))
			except:
				referenceSBP = 9998
			try:
				referenceDBP = int(request.form.get("referenceDBP"))
			except:
				referenceDBP = 9998
			try:
				heartRate = int(request.form.get("heartRate"))
				if heartRate == 0:
					heartRate = 9998
			except:
				heartRate = 9998
			try:
				gender = request.form.get("gender")
			except:
				gender = 'N'

			try:
				sqiInfo = int(request.form.get("sqiInfo"))
			except:
				sqiInfo = 0

			bpLogicInfo = int(request.form.get("bp_Logic",1)) # 0-Perform old BP Correction
															# 1-Perform new BP Correction and also support old BP correction

			directionInfo = int(request.form.get("direction",0)) # 1-Resting Side BP
															# 2-Induced Low BP
															# 3-Induced High BP
															# 0-Direction not available.
			
			durationInfo = int(request.form.get("dataduration",0))# 10 or Multiple of 10s


			result = onnx_model.estimateBP(testid, save_path, samplingf, modelselect, referenceSBP, referenceDBP, heartRate, gender, sqiInfo, bpLogicInfo, directionInfo, durationInfo)
			result = json.loads(result)

			# if app_version <= version_to_check: #old version
			# 	return jsonify({"success":1,"message":result})
			# else:
			# 	pass
			
			return jsonify({"success":1,"message":result})

	except Exception as e:
		print("ee:",e)
		return jsonify({"success":0,"message":"unable to estimate"})


#create_patient_ bp using onnx models
@service_url.route("/estimate/patient/bp/v1", methods=['POST'])
@account
def estimate_patient_bp_v1():
	try:
		if request.method == 'POST':

			app_version= request.form.get("app_version",'1.0.2.64')
			app_version = version.parse(app_version)
			print("app_version:",app_version)
			version_to_check = version.parse('1.0.2.64')
			print("version_to_check:",version_to_check)

			if app_version <= version_to_check: #old version
				print("old version")#,save_path)

				print("request.files:",request.files,type(request.files))

				if 'file' not in request.files:
					return jsonify({"success":0,"message":"no file part"})
				
				print("request.files['file']:",request.files['file'],type(request.files['file']))

				file = request.files['file']
				if file.filename == '':
					return jsonify({"success":1,"message":"no selected file"})
				
				if file:
					# save_path = 'F:/Office Work/Helyxon/Environment/PPG/' + file.filename
					save_path = '/home/PPG-Python/ppg_files/bp_estimation_files/' + file.filename
					file.save(save_path)

				testid, extension = os.path.splitext(file.filename)
			else:
				file= request.form.get("file")
				print("file:",file,type(file))
				# save_path = '/home/PPG-Python/ppg_files/bp_estimation_files/' + file
				save_path = '/var/www/html/ppg/exec/post_denoise/' + file
				print("new version")
				testid =  file.replace(".csv_DenoiseData.csv", "")
				pass

			print("save_path",save_path)
			print("testid:",testid)

			app_version= request.form.get("app_version",'1.0.2.64')
			app_version = version.parse(app_version)
			version_to_check = version.parse('1.0.2.64')

			get_clib = database.get_ppg_cllib_data()

			print("get_clib:",get_clib)

			modelselect= str(get_clib[0]['modelType'])

			# Read Reference SBP and DBP, Gender, HR
			try:
				referenceSBP = int(request.form.get("referenceSBP"))
			except:
				referenceSBP = 9998
			try:
				referenceDBP = int(request.form.get("referenceDBP"))
			except:
				referenceDBP = 9998
			try:
				heartRate = int(request.form.get("heartRate"))
				if heartRate == 0:
					heartRate = 9998
			except:
				heartRate = 9998
			try:
				gender = request.form.get("gender")
			except:
				gender = 'N'

			try:
				sqiInfo = int(request.form.get("sqiInfo"))
			except:
				sqiInfo = 0

			bpLogicInfo = int(get_clib[0]['bpLogicInfo']) # 0-Perform old BP Correction
															# 1-Perform new BP Correction and also support old BP correction
 
			directionInfo = int(request.form.get("direction",0)) # 1-Resting Side BP
															# 2-Induced Low BP
															# 3-Induced High BP
															# 0-Direction not available.
			durationInfo = int(request.form.get("dataduration",0))# 10 or Multiple of 10s

			DataAlignmentFlag = int(get_clib[0]['DataAlignmentFlag'])

			SystolicPeaks = request.form.get("SystolicPeaks",0)

			SystolicPeaks = eval(SystolicPeaks)

			SystolicPeaks = [ int(x) for x in SystolicPeaks]

			try:

				samplingf= int(get_clib[0]['samplingf']) #int(request.form.get("samplingf"))
			except Exception as e:
				print("samplingf err:",samplingf)
				samplingf = 100

			print("payload of onnx:",testid, save_path, samplingf, modelselect, referenceSBP, referenceDBP, heartRate, gender, sqiInfo, bpLogicInfo, directionInfo, durationInfo, DataAlignmentFlag, SystolicPeaks)
 
			result = onnx_model.estimateBP(testid, save_path, samplingf, modelselect, referenceSBP, referenceDBP, heartRate, gender, sqiInfo, bpLogicInfo, directionInfo, durationInfo, SystolicPeaks, DataAlignmentFlag)
			result = json.loads(result)

			print("result:",result)

			# if app_version <= version_to_check: #old version
			# 	return jsonify({"success":1,"message":result})
			# else:
			# 	pass
			
			return jsonify({"success":1,"message":result})

	except Exception as e:
		print("ee:",e)
		return jsonify({"success":0,"message":"unable to estimate"})

#create_patient_ calibration protocol
@service_url.route("/create/calibration/protocol", methods=['POST'])
@account
def create_calibration_protocol():
	try:

		input_json = request.get_json(force=True)
		if 'user_name' not in input_json:
			return jsonify({'success' : 0, 'message' : 'user_name is missing'})

		for i in input_json['calibration']:
			i.update({"id":str(uuid.uuid4())})

		input_data = {"id":str(uuid.uuid4()),"created_at":datetime.now(), "modified_at":datetime.now()}
		input_data.update(input_json)
		get_profile=database.get_operator_demographics(input_data['user_name'],None)

		if len(get_profile) != 0:
			if 'observation_per_visit' not in input_data:
				input_data['observation_per_visit']=3
			create_data=database.create_calibrationprotocol(input_data)
			return jsonify({"success":1,"message":"created successfully"})
		else:
			return jsonify({"success":0,"message":"profile not exist for this user_name"})

	except Exception as e:
		print("e1:",e)
		return jsonify({"success":0,"message":"unable to create"})



#create_patient_ calibration protocol
@service_url.route("/create/calibration/protocol/trail", methods=['POST'])
# @account
def create_calibration_protocol_trail():
	try:

		input_json = request.get_json(force=True)
		if 'user_name' not in input_json:
			return jsonify({'success' : 0, 'message' : 'user_name is missing'})

		get_profile=database.get_operator_demographics(input_json['user_name'],None)

		if len(get_profile) != 0:
			if 'observation_per_visit' not in input_json:
				input_json['observation_per_visit']=3
			create_data=database.create_calibrationprotocol(input_json)
			return jsonify({"success":1,"message":"created successfully"})
		else:
			return jsonify({"success":0,"message":"profile not exist for this user_name"})

	except Exception as e:
		print("e1:",e)
		return jsonify({"success":0,"message":"unable to create"})


#get_patient_ calibration protocol
@service_url.route("/get/calibration/protocol", methods=['GET'])
@account
def get_calibration_protocol():
	"""
	Get the calibration protocol for a user.

	This function receives the user's name, calibration protocol ID, and calibration type as query parameters.
	It retrieves the calibration protocol based on the provided parameters.

	Returns:
		A JSON response containing the calibration protocol data.

	Raises:
		Exception: If there is an error during the retrieval process.
	"""
	try:
		user_name = request.args.get('user_name', None)
		calibration_id = request.args.get('calibration_id', None)
		calibration_type = request.args.get('calibration_type', 1)
		get_data = database.get_calibrationprotocol(calibration_type, user_name, calibration_id)
		return jsonify({"success": 1, "message": get_data})

	except Exception as e:
		print("e1:", e)
		return jsonify({"success": 0, "message": "unable to get"})

#update_patient_ calibration protocol
@service_url.route("/update/calibration/protocol", methods=['POST'])
@account
def update_calibration_protocol():

	"""
	Update the calibration protocol for a user.

	This function receives a JSON input containing the user's name and the calibration protocol ID.
	It checks if the user profile exists and updates the calibration protocol if it does.
	If the calibration protocol ID does not exist, it returns an error message.

	Returns:
		A JSON response indicating the success or failure of the update.

	Raises:
		Exception: If there is an error during the update process.
	"""
	try:
		input_json = request.get_json(force=True)
		if 'user_name' not in input_json:
			return jsonify({'success' : 0, 'message' : 'user_name is missing'})

		get_profile = database.get_operator_demographics(input_json['user_name'], None)
		if len(get_profile) != 0:
			input_json.update({"modified_at": datetime.now()})
			if 'observation_per_visit' not in input_json:
				input_json['observation_per_visit']=3

			if database.check_calibrationprotocol(input_json['user_name'], input_json['id']) == 1:
				update_data = database.update_calibrationprotocol(input_json)
				return jsonify({"success": 1, "message": "updated successfully"})
			else:
				return jsonify({"success": 1, "message": "id does not exist"})
		else:
			return jsonify({"success": 0, "message": "profile does not exist for this user_name"})

	except Exception as e:
		print("e1:", e)
		return jsonify({"success": 0, "message": "unable to update"})



#update_patient_ calibration protocol
@service_url.route("/update/calibration/protocol/trail", methods=['POST'])
# @account
def update_calibration_protocol_trail():

	"""
	Update the calibration protocol for a user.

	This function receives a JSON input containing the user's name and the calibration protocol ID.
	It checks if the user profile exists and updates the calibration protocol if it does.
	If the calibration protocol ID does not exist, it returns an error message.

	Returns:
		A JSON response indicating the success or failure of the update.

	Raises:
		Exception: If there is an error during the update process.
	"""
	try:
		input_json = request.get_json(force=True)
		if 'user_name' not in input_json:
			return jsonify({'success' : 0, 'message' : 'user_name is missing'})

		get_profile = database.get_operator_demographics(input_json['user_name'], None)
		if len(get_profile) != 0:
			input_json.update({"modified_at": datetime.now()})

			if database.check_calibrationprotocol(input_json['user_name'], input_json['id']) == 1:
				if 'observation_per_visit' not in input_json:
					input_json['observation_per_visit']=3
				update_data = database.update_calibrationprotocol(input_json)
				return jsonify({"success": 1, "message": "updated successfully"})
			else:
				return jsonify({"success": 1, "message": "id does not exist"})
		else:
			return jsonify({"success": 0, "message": "profile does not exist for this user_name"})

	except Exception as e:
		print("e1:", e)
		return jsonify({"success": 0, "message": "unable to update"})


#create admin site
@service_url.route("/create/admin/site", methods=['POST'])
@account
def create_admin_site():

	try:
		input_json = request.get_json(force=True)
		if 'user_name' not in input_json:
			return jsonify({'success' : 0, 'message' : 'user_name is missing'})

		get_profile = database.get_operator_demographics(input_json['user_name'], None)
		if len(get_profile) != 0:

			input_data=({"id":str(uuid.uuid4()),"created_at":datetime.now(), "modified_at":datetime.now(), "site_name":input_json['site_name'],"site_address":input_json['site_address'], "is_active":True})
			create_site = database.create_adminsite(input_data)
			return jsonify({"success": 1, "message": "created successfully"})

		else:
			return jsonify({"success": 0, "message": "profile does not exist for this user_name"})

	except Exception as e:
		print("e1:", e)
		return jsonify({"success": 0, "message": "unable to create"})


#create admin site
@service_url.route("/create/admin/site/trail", methods=['POST'])
# @account
def create_admin_site_trail():

	try:
		input_json = request.get_json(force=True)

		if 'user_name' not in input_json:
			return jsonify({'success' : 0, 'message' : 'user_name is missing'})

		get_profile = database.get_operator_demographics(input_json['user_name'], None)
		if len(get_profile) != 0:

			input_data=({"id":input_json['id'],"created_at":datetime.now(), "modified_at":datetime.now(), "site_name":input_json['site_name'],"site_address":input_json['site_address'], "is_active":True})

			create_site = database.create_adminsite(input_data)
			return jsonify({"success": 1, "message": "created successfully"})

		else:
			return jsonify({"success": 0, "message": "profile does not exist for this user_name"})

	except Exception as e:
		print("e1:", e)
		return jsonify({"success": 0, "message": "unable to create"})


#get admin site
@service_url.route("/get/admin/site", methods=['GET'])
@account
def get_admin_site():

	try:
		user_name=request.args.get('user_name',None)
		get_profile = database.get_operator_demographics(user_name, None)
		if len(get_profile) != 0:
			get_site = database.get_adminsite()
			return jsonify({"success": 1, "message": get_site})
		else:
			return jsonify({"success": 0, "message": "profile does not exist for this user_name"})

	except Exception as e:
		print("e1:", e)
		return jsonify({"success": 0, "message": "unable to get"})

#update admin site
@service_url.route("/update/admin/site", methods=['POST'])
@account
def update_admin_site():

	try:
		input_json = request.get_json(force=True)
		if 'user_name' not in input_json:
			return jsonify({'success' : 0, 'message' : 'user_name is missing'})

		get_profile = database.get_operator_demographics(input_json['user_name'], None)
		if len(get_profile) != 0:

			input_data=({"id":input_json['id'], "modified_at":datetime.now(),"site_address":input_json['site_address'], "site_name":input_json['site_name']})
			create_site = database.update_adminsite(input_data)

			return jsonify({"success": 1, "message": "updated successfully"})
			
		else:
			return jsonify({"success": 0, "message": "profile does not exist for this user_name"})

	except Exception as e:
		print("e1:", e)
		return jsonify({"success": 0, "message": "unable to update"})

#update admin site
@service_url.route("/update/admin/site/trail", methods=['POST'])
# @account
def update_admin_site_trail():

	try:
		input_json = request.get_json(force=True)
		if 'user_name' not in input_json:
			return jsonify({'success' : 0, 'message' : 'user_name is missing'})

		get_profile = database.get_operator_demographics(input_json['user_name'], None)
		if len(get_profile) != 0:

			input_data=({"id":input_json['id'], "modified_at":datetime.now(),"site_address":input_json['site_address'], "site_name":input_json['site_name']})
			create_site = database.update_adminsite(input_data)

			return jsonify({"success": 1, "message": "updated successfully"})
			
		else:
			return jsonify({"success": 0, "message": "profile does not exist for this user_name"})

	except Exception as e:
		print("e1:", e)
		return jsonify({"success": 0, "message": "unable to update"})


#create_ admin calibration protocol
@service_url.route("/create/admin/protocol", methods=['POST'])
@account
def create_admin_protocol():
	try:

		input_json = request.get_json(force=True)
		if 'user_name' not in input_json:
			return jsonify({'success' : 0, 'message' : 'user_name is missing'})

		for i in input_json['calibration']:
			i.update({"id":str(uuid.uuid4())})

		input_data = {"id":str(uuid.uuid4()),"created_at":datetime.now(), "modified_at":datetime.now()}
		input_data.update(input_json)
		get_profile=database.get_operator_demographics(input_data['user_name'],None)

		if len(get_profile) != 0:
			
			if 'observation_per_visit' not in input_data:
				input_data['observation_per_visit']=3

			create_data=database.create_adminprotocol(input_data)
			return jsonify({"success":1,"message":"created successfully"})
		else:
			return jsonify({"success":0,"message":"profile not exist for this user_name"})

	except Exception as e:
		print("e1:",e)
		return jsonify({"success":0,"message":"unable to create"})


#create_ admin calibration protocol
@service_url.route("/create/admin/protocol/trail", methods=['POST'])
# @account
def create_admin_protocol_trail():
	try:

		input_json = request.get_json(force=True)
		if 'user_name' not in input_json:
			return jsonify({'success' : 0, 'message' : 'user_name is missing'})

		input_data = {"id":input_json['id'],"created_at":datetime.now(), "modified_at":datetime.now()}
		input_data.update(input_json)

		if 'observation_per_visit' not in input_data:
			input_data['observation_per_visit']=3

		get_profile=database.get_operator_demographics(input_data['user_name'],None)

		if len(get_profile) != 0:
			create_data=database.create_adminprotocol(input_data)
			return jsonify({"success":1,"message":"created successfully"})
		else:
			return jsonify({"success":0,"message":"profile not exist for this user_name"})

	except Exception as e:
		print("e1:",e)
		return jsonify({"success":0,"message":"unable to create"})


#get_admin_ calibration protocol
@service_url.route("/get/admin/protocol", methods=['GET'])
@account
def get_admin_protocol():

	try:
		user_name = request.args.get('user_name', None)
		calibration_id = request.args.get('calibration_id', None)
		calibration_type = request.args.get('calibration_type', 1) #1-all and 2 - specific
		get_data = database.get_adminprotocol(calibration_type, user_name, calibration_id)
		return jsonify({"success": 1, "message": get_data})

	except Exception as e:
		print("e1:", e)
		return jsonify({"success": 0, "message": "unable to get"})

#update_admin calibration protocol
@service_url.route("/update/admin/protocol", methods=['POST'])
@account
def update_admin_protocol():

	try:
		input_json = request.get_json(force=True)
		if 'user_name' not in input_json:
			return jsonify({'success' : 0, 'message' : 'user_name is missing'})

		get_profile = database.get_operator_demographics(input_json['user_name'], None)
		if len(get_profile) != 0:
			input_json.update({"modified_at": datetime.now()})

			if 'observation_per_visit' not in input_json:
				input_json['observation_per_visit']=3

			if database.check_adminprotocol(input_json['user_name'], input_json['id']) == 1:
				update_data = database.update_adminprotocol(input_json)
				return jsonify({"success": 1, "message": "updated successfully"})
			else:
				return jsonify({"success": 1, "message": "id does not exist"})
		else:
			return jsonify({"success": 0, "message": "profile does not exist for this user_name"})

	except Exception as e:
		print("e1:", e)
		return jsonify({"success": 0, "message": "unable to update"})


#update_admin calibration protocol
@service_url.route("/update/admin/protocol/trail", methods=['POST'])
# @account
def update_admin_protocol_trail():

	try:
		input_json = request.get_json(force=True)
		if 'user_name' not in input_json:
			return jsonify({'success' : 0, 'message' : 'user_name is missing'})

		get_profile = database.get_operator_demographics(input_json['user_name'], None)
		if len(get_profile) != 0:
			input_json.update({"modified_at": datetime.now()})

			if 'observation_per_visit' not in input_json:
				input_json['observation_per_visit']=3

			if database.check_adminprotocol(input_json['user_name'], input_json['id']) == 1:
				update_data = database.update_adminprotocol(input_json)
				return jsonify({"success": 1, "message": "updated successfully"})
			else:
				return jsonify({"success": 1, "message": "id does not exist"})
		else:
			return jsonify({"success": 0, "message": "profile does not exist for this user_name"})

	except Exception as e:
		print("e1:", e)
		return jsonify({"success": 0, "message": "unable to update"})

#get_operator_profile list
@service_url.route("/get/operator/list", methods=['GET'])
@account
def get_operator_list():
	try:
		get_calibration=database.get_operator_list()

		return jsonify({"success":1,"message":get_calibration})
	except Exception as e:
		print("e5:",e)
		return jsonify({"success":0,"message":"unable to get"})


#get_patient measurement data report 
@service_url.route("/get/patient/measurement/report", methods=['GET'])
@account
def get_patient_measurement_report():
	try:
		uhid=request.args.get('uhid',None)
		from_date=request.args.get('from_date',None)
		to_date=request.args.get('to_date',None)

		if uhid != None and uhid != "null":
			patient_data=patient_measurement_data(from_date,to_date,uhid)
			final_data=[patient_data]
		else:
			patient_list=database.get_measurement_patient_list(from_date,to_date)
			final_data=[]
			for i in patient_list:
				if not i.startswith("NH"):
					continue

				if i.startswith("BH"):
					continue

				patient_data=patient_measurement_data(from_date,to_date,i)
				final_data.append(patient_data)

		# final_data.sort(key=lambda x: x['measurement'][0]['created_at'], reverse=True)
		final_data=sorted(final_data,key=lambda i:(i['measurement'][0]['created_at']),reverse=True)

		for i in final_data:			
			if 'measurement' in i:
				for j in i['measurement']:
					if 'devicedetails' in j:
						if type(j['devicedetails']) != dict:
							j['devicedetails']=json.loads(j['devicedetails'])

		return jsonify({"success":1,"message":final_data})
	except Exception as e:
		print("e15:",e)
		return jsonify({"success":0,"message":"unable to get"})

#get_patient measurement data report 
@service_url.route("/get/patient/last/measurement", methods=['GET'])
# @account
def get_patient_last_measurement_report():
	try:
		uhid=request.args.get('uhid',None)
		patient_data=database.get_patient_last_measurement(uhid)
		return jsonify({"success":1,"message":patient_data})
	except Exception as e:
		print("e5:",e)
		return jsonify({"success":0,"message":"unable to get"})
	

#get_patient measurement data report 
@service_url.route("/get/patient/duplicate/measurement", methods=['GET'])
# @account
def get_duplicate_measurement_report():
	try:
		final_data=[]
		patient_data=database.get_dulicate_dump()
		count=0
		for i in patient_data:
			if not i['uhid'].startswith("NH"):
					continue

			if i['uhid'].startswith("BH"):
				continue
			if 'recordingstarttime' in i and 'recordingendtime' in i:
				if i['recordingstarttime']==i['recordingendtime']:
					del(i['_id'])
					count+=1
					
					final_data.append(i)

		return jsonify({"success":1,"message":list(final_data)})
	except Exception as e:
		print("e5:",e)
		return jsonify({"success":0,"message":"unable to get"})

#get_patient measurement data report 
@service_url.route("/get/patient/measurement/report/trail", methods=['GET'])
# @account
def get_patient_measurement_report_trail():
	try:
		uhid=request.args.get('uhid',None)
		from_date=request.args.get('from_date',None)
		to_date=request.args.get('to_date',None)

		if uhid != None and uhid != "null":
			patient_data=patient_measurement_data(from_date,to_date,uhid)
			final_data=[patient_data]
		else:
			patient_list=database.get_measurement_patient_list(from_date,to_date)
			final_data=[]
			for i in patient_list:
				patient_data=patient_measurement_data(from_date,to_date,i)
				final_data.append(patient_data)

		# final_data=sorted(final_data,key=lambda i:(i['measurement'][0]['created_at']),reverse=True)
		final_data=sorted(final_data,key=lambda i:(i['measurement'][0]['created_at']),reverse=True)
		for i in final_data:
			if 'measurement' in i:
				for j in i['measurement']:
					if 'devicedetails' in j:
						if type(j['devicedetails']) != dict:
							j['devicedetails']=json.loads(j['devicedetails'])

		return jsonify({"success":1,"message":final_data})
	except Exception as e:
		print("e51:",e)
		return jsonify({"success":0,"message":"unable to get"})

def patient_measurement_data(from_date,to_date,uhid):
	try:
		patient_data={}
		get_measurement=database.get_patient_measurement_report(from_date,to_date,uhid)
		patient_data['measurement']=get_measurement
		try:
			for i in get_measurement:
				if "questions" not in i:
					i["questions"]=[]

				if "recordingstarttime" not in i:
					i["recordingstarttime"]=""

				if "recordingendtime" not in i or i["recordingendtime"]=="":
					formatted_time = i["created_at"].strftime("%d-%m-%YT%I:%M:%S.") + str(i["created_at"].microsecond)[:3] + i["created_at"].strftime(" %p").lower()
					i["recordingendtime"]=str(formatted_time)

				try:
					new_data_to_add = []
					if 'devicedetails' in i or 'estimatedres' in i or 'gtbp' in i or 'refbp' in i:
						new_data = {}
						if type(i['devicedetails'])==str:
							i['devicedetails'] = json.loads(i['devicedetails'])

						for key,value in i.items():
							if isinstance(value,dict):
								for key1,value1 in value.items():
									new_data = {key1:value1}
									new_data_to_add.append(new_data)

						for new_data in new_data_to_add:
							i.update(new_data)

				except Exception as e:
					print("measurement err:",e)

		except:
			pass
		try:
			vital_data = database.get_patient_vitals(uhid)[0]
			patient_data['vital_details'] = vital_data
		except Exception as e:
			patient_data['vital_details']={}

		try:
			health_record=get_patienthealth_record(uhid)
			if health_record[0]['health_status']=='Select Health Status':
				health_record[0]['health_status']=""

			patient_data['health_record']=health_record[0]
			patient_data.update(health_record[0])
		except Exception as e:
			print("e:",e)
			patient_data['health_record']={}

		try:
			vital_data = database.get_patient_vitals(uhid)[0]
			# Flattening vital_details
			patient_data.update(vital_data)
		except Exception as e:
			print("Error fetching vitals:", e)

		try:
			# uhid =encrypt_raw_data(uhid) #uhid encryption
			get_profile=database.get_patient_demographics(uhid,None,None,None)
			site_details=database.get_patient_sitedetails(get_profile[0]['id'])
			patient_data['operator_name']=site_details[0]['operator_name']
			patient_data['device_details']=site_details[0]['device_details']
			patient_data['device_address']=site_details[0]['device_address']
			patient_data['device_brand']=site_details[0]['device_brand']
			patient_data['site_name']=site_details[0]['site_name']
		except Exception as e:
			print("e:",e)
			patient_data['operator_name'] = ""
			patient_data['device_details'] = ""
			patient_data['device_address'] = ""
			patient_data['device_brand'] = ""
			patient_data['site_name'] = ""


		try:
			patient_data['age'] = get_profile[0]['age']
			patient_data['gender'] = get_profile[0]['gender']
			patient_data['ethnicity'] = get_profile[0]['ethnicity']
			get_health = database.get_patient_healthrecord(get_profile[0]['uhid'])
			patient_data['chief_complaint'] = get_health[0]['chief_complaint']
			if 'notes' not in get_health:
				get_health[0]['notes']=""
			patient_data['notes'] = get_health[0]['notes']
			patient_data['site_name'] = site_details[0]['site_name']
			patient_data['device_address'] = site_details[0]['device_address']
			patient_data['operator_name'] = site_details[0]['operator_name']
			patient_data['date_of_registration'] = get_profile[0]['created_at'].date()
			patient_data['registration_complete_time'] = get_profile[0]['created_at']
			get_measuremnet = database.get_patient_measurement(get_profile[0]['uhid'])


			if 'questions' in get_measuremnet[0]:
				if len(get_measuremnet[0]['questions'])!=0:
					patient_data['measurement_prequisite']=True
				else:
					patient_data['measurement_prequisite']=True
			else:
				patient_data['measurement_prequisite']=True

			patient_data['measurement_complete_time'] = get_measuremnet[0]['created_at']
			patient_data['software_version'] = 'V1.4'
		except Exception as e:
			print("patient_data ee:",e)
			patient_data['age'] = ""
			patient_data['gender'] = ""
			patient_data['ethnicity'] = ""
			patient_data['chief_complaint'] = ""
			patient_data['notes'] = ""
			patient_data['site_name'] =""
			patient_data['device_address'] =""
			patient_data['operator_name'] =""
			patient_data['date_of_registration'] =""
			patient_data['registration_complete_time'] =""
			patient_data['measurement_complete_time'] = ""
			patient_data['measurement_prequisite']=False
			patient_data['software_version'] = 'V1.4'

		return patient_data
	except Exception as e:
		print("e5:",e)
		return {}

#execution_summary_report
@service_url.route("/execution/summary/report/old", methods=['GET'])
# @account
def execution_summary_report_old():
	try:
		from_date=request.args.get('from_date',None)
		to_date=request.args.get('to_date',None)
		compute_server=request.args.get('compute_server',0)

		if from_date== None:
			from_date = '2021-01-01'

		if to_date== None:
			to_date = str(datetime.now().date())

		get_patient=database.get_registered_patient_list(from_date,to_date)#get list of measured patient uhid for selected date

		from_date1 = datetime.strptime(from_date, "%Y-%m-%d")
		to_date1 = datetime.strptime(to_date, "%Y-%m-%d")

		# total_measured_episodes = database.get_total_measurement_data(from_date1, to_date1)

		total_male=0
		total_female=0
		total_patient=0

		total_measured_episodes_count = 0#len(total_measured_episodes)0

		completed_measurement_count = 0
		incompleted_measurement_count = 0

		prehypertension = 0
		prehypertension_male = 0
		prehypertension_female = 0
		
		hypertension_stage1 = 0	
		hypertension_stage1_male = 0
		hypertension_stage1_female = 0
		
		hypertension_stage2 = 0
		hypertension_stage2_male = 0
		hypertension_stage2_female = 0

		normal = 0
		normal_male = 0
		normal_female = 0

		Group_35_45=0
		Group_46_55=0
		Group_56_65=0
		Group_66_75=0
		Group_above_75=0
		Group_below_35=0

		lost_to_followup=0

		total_uhid_list = []
		completed_uhid_list = []
		incompleted_uhid_list = []
		lost_uhid_list = []

		for uhid in get_patient:
			if compute_server == 0:
				if not uhid.startswith("NH"):
					continue

			total_uhid_list.append(uhid)


			measurement_data = database.get_measurement_date_list(uhid)
			subject_measurement_status = measurement_data[0]
			total_measured_episodes_count += measurement_data[1]
			patient_data = database.get_patient_demographics(uhid,None,None,None)

			try:
				#Condition 1 : Subjects Registered but no data available, Registration is completed one month from the current date.
				
				if subject_measurement_status == False:
					current_date = datetime.now()
					one_month_ago = current_date - relativedelta(months=1)
					patient_account_created = patient_data[0]['created_at']
					date_counts = measurement_data[1]
					ppg_recods = measurement_data[2]
					date_grouping = measurement_data[3]
					# print("uhid : ",uhid,", date_counts:",date_counts)
					# print("uhid : ",uhid,", ppg_recods:",ppg_recods)
					# print("uhid : ",uhid,", date_grouping:",date_grouping)
					
					if date_counts == 0:
						if one_month_ago > patient_account_created:
							lost_to_followup += 1
							lost_uhid_list.append(uhid)
						else:
							incompleted_measurement_count+=1
							incompleted_uhid_list.append(uhid)

					#Condition 2 : Subjects having less than 6 records,  Last PPG record is recorded one month ago from the current date.

					elif date_counts < 6 and date_counts != 0:

						org_date = list(set(ppg_recods))
						org_date = [datetime.strptime(date, "%Y-%m-%d") for date in org_date]

						# Sort in reverse order
						org_date.sort(reverse=True)
						last_ppg_created = org_date[0]

						if one_month_ago > last_ppg_created:
							lost_to_followup += 1
							lost_uhid_list.append(uhid)
						else:
							incompleted_measurement_count+=1
							incompleted_uhid_list.append(uhid)

					else:
						#if a subject have more than 2 visit then if they completed atleast each 3 recors for 2 visit it considerd as completed else its incompleted
						min_2date_count = 0
						for i in date_grouping:
							if i['count'] >= 3:
								min_2date_count+=1

							if min_2date_count <=2 :
								break

						if min_2date_count==2:
							completed_measurement_count += 1
							completed_uhid_list.append(uhid)
						else:
							incompleted_measurement_count += 1
							incompleted_uhid_list.append(uhid)
				else:
					completed_measurement_count += 1
					completed_uhid_list.append(uhid)

			except Exception as e:
				print("e:",e)

			if len(patient_data)==0:
				continue
			patient_data = patient_data[0]
			patient_gender = patient_data['gender']

			if patient_gender.lower() == 'male':
				total_male +=1
			else:
				total_female +=1


			if 35 <= int(patient_data['age']) <= 45:
				Group_35_45 += 1
			elif 46 <= int(patient_data['age']) <= 55:
				Group_46_55 += 1
			elif 56 <= int(patient_data['age']) <= 65:
				Group_56_65 += 1
			elif 66 <= int(patient_data['age']) <= 75:
				Group_66_75 += 1
			elif 75 <= int(patient_data['age']):
				Group_above_75 += 1
			elif 35 >= int(patient_data['age']):
				Group_below_35 += 1
				

			# if subject_measurement_status == True: #completed all count
			# 	completed_measurement_count += 1
			# else: #completed half and followup needed
			# 	# if date_counts !=0:
			# 	incompleted_measurement_count += 1

			total_patient+=1

			get_health_data = database.get_patient_healthrecord(uhid)
			get_health_status = get_health_data[0]['health_status']

			if get_health_status == 'Prehypertension':
				prehypertension += 1
 
				if patient_gender == 'male':
					prehypertension_male +=1
				else:
					prehypertension_female +=1

			elif get_health_status == 'Stage 1 hypertension':
				hypertension_stage1 += 1
				
				if patient_gender == 'male':
					hypertension_stage1_male +=1
				else:
					hypertension_stage1_female +=1
				

			elif get_health_status == 'Stage 2 hypertension':
				hypertension_stage2 += 1
			
				if patient_gender == 'male':
					hypertension_stage2_male +=1
				else:
					hypertension_stage2_female +=1

			elif get_health_status == 'Normal' or get_health_status == 'Select Health Status':
				normal += 1
			
				if patient_gender == 'male':
					normal_male +=1
				else:
					normal_female +=1


			# break

		final_result = {"unique_measurement_count":completed_measurement_count,"repeat_measurement_count":incompleted_measurement_count,"total_episodes_count":total_measured_episodes_count,"total_patients_count":total_patient,"total_male_count":total_male,"total_female_count":total_female,"upcomimg_unique_measurement_count":incompleted_measurement_count,"prehypertension":prehypertension,"hypertension_stage1":hypertension_stage1,"hypertension_stage2":hypertension_stage2,
		"prehypertension_male":prehypertension_male,"prehypertension_female":prehypertension_female,"hypertension_stage1_male":hypertension_stage1_male,"hypertension_stage1_female":hypertension_stage1_female,"hypertension_stage2_male":hypertension_stage2_male,"hypertension_stage2_female":hypertension_stage2_female,"normal":normal,"normal_male":normal_male,"normal_female":normal_female,"group_35_45":Group_35_45,"group_46_55":Group_46_55,"group_56_65":Group_56_65,"group_66_75":Group_66_75,"lost_to_followup":lost_to_followup,"group_above_75":Group_above_75,"group_below_35":Group_below_35,"total_uhid_list":total_uhid_list,"completed_uhid_list":completed_uhid_list,"incompleted_uhid_list":incompleted_uhid_list,"lost_uhid_list":lost_uhid_list
}

		return jsonify({"success":1,"message":final_result})

	except Exception as e:
		print("e1:",e)
		return jsonify({"success":0,"message":"unable to get report"})


#create_patient_ profile based measurement
@service_url.route("/execution/summary/dumpreport/", methods=['GET'])
def execution_summary_report_dump():
	try:

		from_date=request.args.get('from_date',None)
		to_date=request.args.get('to_date',None)

		get_patient=database.get_registered_patient_list(from_date,to_date)#get list of measured patient uhid for selected date
		print("get_patient",get_patient)

		count=0
		for uhid in get_patient:
			load_data = execution_summary_report_calculation(uhid)

			if load_data == ' unable to create summary report':
				break

			count += 1
			print(count,", load_data:",load_data,", uhid:",uhid)
		
		return jsonify({"success":1,"message":"profile loaded successfully"})

	except Exception as e:
		print("e1:",e)
		return jsonify({"success":0,"message":"unable to load"})


#execution_summary_report
@service_url.route("/execution/summary/report", methods=['GET'])
# @account
def execution_summary_report():
	try:
		from_date=request.args.get('from_date',None)
		to_date=request.args.get('to_date',None)
		compute_server=request.args.get('compute_server',0)

		if from_date== None:
			from_date = '2024-01-01'

		if to_date== None:
			to_date = str(datetime.now().date())

		get_patient=database.get_registered_patient_list(from_date,to_date)#get list of measured patient uhid for selected date
		print("get_patient:",get_patient)


		total_male=0
		total_female=0
		total_patient=0

		total_measured_episodes_count = 0#len(total_measured_episodes)0

		completed_measurement_count = 0
		incompleted_measurement_count = 0

		prehypertension = 0
		prehypertension_male = 0
		prehypertension_female = 0
		
		hypertension_stage1 = 0	
		hypertension_stage1_male = 0
		hypertension_stage1_female = 0
		
		hypertension_stage2 = 0
		hypertension_stage2_male = 0
		hypertension_stage2_female = 0

		normal = 0
		normal_male = 0
		normal_female = 0

		Group_35_45=0
		Group_46_55=0
		Group_56_65=0
		Group_66_75=0
		Group_above_75=0
		Group_below_35=0

		lost_to_followup=0

		completed_uhid_list=[]
		total_uhid_list=[]
		incompleted_uhid_list=[]
		lost_uhid_list=[]

		for uhid in get_patient:
			if compute_server == 0:
				if not uhid.startswith("NH"):
					continue

			get_ppg_mesurement = database.get_measurement_summery_data(uhid)

			if len(get_ppg_mesurement) != 0:

				total_male += get_ppg_mesurement[0]['total_male_count']
				total_female += get_ppg_mesurement[0]['total_female_count']
				total_patient += get_ppg_mesurement[0]['total_patients_count']

				total_measured_episodes_count += get_ppg_mesurement[0]['total_episodes_count']

				completed_measurement_count += get_ppg_mesurement[0]['unique_measurement_count']
				incompleted_measurement_count += get_ppg_mesurement[0]['upcomimg_unique_measurement_count']

				prehypertension += get_ppg_mesurement[0]['prehypertension']
				prehypertension_male += get_ppg_mesurement[0]['prehypertension_male']
				prehypertension_female += get_ppg_mesurement[0]['prehypertension_female']
				
				hypertension_stage1 += get_ppg_mesurement[0]['hypertension_stage1']
				hypertension_stage1_male += get_ppg_mesurement[0]['hypertension_stage1_male']
				hypertension_stage1_female += get_ppg_mesurement[0]['hypertension_stage1_female']
				
				hypertension_stage2 += get_ppg_mesurement[0]['hypertension_stage2']
				hypertension_stage2_male += get_ppg_mesurement[0]['hypertension_stage2_male']
				hypertension_stage2_female += get_ppg_mesurement[0]['hypertension_stage2_female']

				normal += get_ppg_mesurement[0]['normal']
				normal_male += get_ppg_mesurement[0]['normal_male']
				normal_female += get_ppg_mesurement[0]['normal_female']

				Group_35_45 += get_ppg_mesurement[0]['group_35_45']
				Group_46_55 += get_ppg_mesurement[0]['group_46_55']
				Group_56_65 += get_ppg_mesurement[0]['group_56_65']
				Group_66_75 += get_ppg_mesurement[0]['group_66_75']
				Group_above_75 += get_ppg_mesurement[0]['group_above_75']
				Group_below_35 += get_ppg_mesurement[0]['group_below_35']

				lost_to_followup += get_ppg_mesurement[0]['lost_to_followup']

				completed_uhid_list.extend(get_ppg_mesurement[0]['completed_uhid_list'])
				total_uhid_list.extend(get_ppg_mesurement[0]['total_uhid_list'])
				incompleted_uhid_list.extend(get_ppg_mesurement[0]['incompleted_uhid_list'])
				lost_uhid_list.extend(get_ppg_mesurement[0]['lost_uhid_list'])

		final_result = {"unique_measurement_count":completed_measurement_count,"repeat_measurement_count":incompleted_measurement_count,"total_episodes_count":total_measured_episodes_count,"total_patients_count":total_patient,"total_male_count":total_male,"total_female_count":total_female,"upcomimg_unique_measurement_count":incompleted_measurement_count,"prehypertension":prehypertension,"hypertension_stage1":hypertension_stage1,"hypertension_stage2":hypertension_stage2,
		"prehypertension_male":prehypertension_male,"prehypertension_female":prehypertension_female,"hypertension_stage1_male":hypertension_stage1_male,"hypertension_stage1_female":hypertension_stage1_female,"hypertension_stage2_male":hypertension_stage2_male,"hypertension_stage2_female":hypertension_stage2_female,"normal":normal,"normal_male":normal_male,"normal_female":normal_female,"group_35_45":Group_35_45,"group_46_55":Group_46_55,"group_56_65":Group_56_65,"group_66_75":Group_66_75,"lost_to_followup":lost_to_followup,"group_above_75":Group_above_75,"group_below_35":Group_below_35,"total_uhid_list":total_uhid_list,"completed_uhid_list":completed_uhid_list,"incompleted_uhid_list":incompleted_uhid_list,"lost_uhid_list":lost_uhid_list}

		return jsonify({"success":1,"message":final_result})

	except Exception as e:
		print("e1:",e)
		return jsonify({"success":0,"message":"unable to get report"})


def execution_summary_report_calculation(get_patient):
	try:

		get_patient = [get_patient]

		total_male=0
		total_female=0
		total_patient=0

		total_measured_episodes_count = 0#len(total_measured_episodes)0

		completed_measurement_count = 0
		incompleted_measurement_count = 0

		prehypertension = 0
		prehypertension_male = 0
		prehypertension_female = 0
		
		hypertension_stage1 = 0	
		hypertension_stage1_male = 0
		hypertension_stage1_female = 0
		
		hypertension_stage2 = 0
		hypertension_stage2_male = 0
		hypertension_stage2_female = 0

		normal = 0
		normal_male = 0
		normal_female = 0

		Group_35_45=0
		Group_46_55=0
		Group_56_65=0
		Group_66_75=0
		Group_above_75=0
		Group_below_35=0

		lost_to_followup=0

		total_uhid_list = []
		completed_uhid_list = []
		incompleted_uhid_list = []
		lost_uhid_list = []

		for uhid in get_patient:

			total_uhid_list.append(uhid)

			measurement_data = database.get_measurement_date_list(uhid)
			subject_measurement_status = measurement_data[0]
			total_measured_episodes_count += measurement_data[1]
			patient_data = database.get_patient_demographics(uhid,None,None,None)

			try:
				#Condition 1 : Subjects Registered but no data available, Registration is completed one month from the current date.
				
				if subject_measurement_status == False:
					current_date = datetime.now()
					one_month_ago = current_date - relativedelta(months=1)
					patient_account_created = patient_data[0]['created_at']
					date_counts = measurement_data[1]
					ppg_recods = measurement_data[2]
					date_grouping = measurement_data[3]
					# print("uhid : ",uhid,", date_counts:",date_counts)
					# print("uhid : ",uhid,", ppg_recods:",ppg_recods)
					# print("uhid : ",uhid,", date_grouping:",date_grouping)
					
					if date_counts == 0:
						if one_month_ago > patient_account_created:
							lost_to_followup += 1
							lost_uhid_list.append(uhid)
						else:
							incompleted_measurement_count+=1
							incompleted_uhid_list.append(uhid)

					#Condition 2 : Subjects having less than 6 records,  Last PPG record is recorded one month ago from the current date.

					elif date_counts < 6 and date_counts != 0:

						org_date = list(set(ppg_recods))
						org_date = [datetime.strptime(date, "%Y-%m-%d") for date in org_date]

						# Sort in reverse order
						org_date.sort(reverse=True)
						last_ppg_created = org_date[0]

						if one_month_ago > last_ppg_created:
							lost_to_followup += 1
							lost_uhid_list.append(uhid)
						else:
							incompleted_measurement_count+=1
							incompleted_uhid_list.append(uhid)

					else:
						#if a subject have more than 2 visit then if they completed atleast each 3 recors for 2 visit it considerd as completed else its incompleted
						min_2date_count = 0
						for i in date_grouping:
							if i['count'] >= 3:
								min_2date_count+=1

							if min_2date_count <=2 :
								break

						if min_2date_count==2:
							completed_measurement_count += 1
							completed_uhid_list.append(uhid)
						else:
							incompleted_measurement_count += 1
							incompleted_uhid_list.append(uhid)
				else:
					completed_measurement_count += 1
					completed_uhid_list.append(uhid)

			except Exception as e:
				print("e:",e)

			if len(patient_data)==0:
				continue
			patient_data = patient_data[0]
			patient_gender = patient_data['gender']

			if patient_gender.lower() == 'male':
				total_male +=1
			else:
				total_female +=1


			if 35 <= int(patient_data['age']) <= 45:
				Group_35_45 += 1
			elif 46 <= int(patient_data['age']) <= 55:
				Group_46_55 += 1
			elif 56 <= int(patient_data['age']) <= 65:
				Group_56_65 += 1
			elif 66 <= int(patient_data['age']) <= 75:
				Group_66_75 += 1
			elif 75 <= int(patient_data['age']):
				Group_above_75 += 1
			elif 35 >= int(patient_data['age']):
				Group_below_35 += 1
			
			total_patient+=1

			get_health_data = database.get_patient_healthrecord(uhid)
			get_health_status = get_health_data[0]['health_status']

			if get_health_status == 'Prehypertension':
				prehypertension += 1
 
				if patient_gender == 'male':
					prehypertension_male +=1
				else:
					prehypertension_female +=1

			elif get_health_status == 'Stage 1 hypertension':
				hypertension_stage1 += 1
				
				if patient_gender == 'male':
					hypertension_stage1_male +=1
				else:
					hypertension_stage1_female +=1
				

			elif get_health_status == 'Stage 2 hypertension':
				hypertension_stage2 += 1
			
				if patient_gender == 'male':
					hypertension_stage2_male +=1
				else:
					hypertension_stage2_female +=1

			elif get_health_status == 'Normal':
				normal += 1
			
				if patient_gender == 'male':
					normal_male +=1
				else:
					normal_female +=1

		final_result = {"id":str(uuid.uuid4()),"created_at":datetime.now(),"modified_at":datetime.now(),"created_date":str(datetime.now().date()),"modified_date":str(datetime.now().date()),"uhid":uhid,"unique_measurement_count":completed_measurement_count,"repeat_measurement_count":incompleted_measurement_count,"total_episodes_count":total_measured_episodes_count,"total_patients_count":total_patient,"total_male_count":total_male,"total_female_count":total_female,"upcomimg_unique_measurement_count":incompleted_measurement_count,"prehypertension":prehypertension,"hypertension_stage1":hypertension_stage1,"hypertension_stage2":hypertension_stage2,
		"prehypertension_male":prehypertension_male,"prehypertension_female":prehypertension_female,"hypertension_stage1_male":hypertension_stage1_male,"hypertension_stage1_female":hypertension_stage1_female,"hypertension_stage2_male":hypertension_stage2_male,"hypertension_stage2_female":hypertension_stage2_female,"normal":normal,"normal_male":normal_male,"normal_female":normal_female,"group_35_45":Group_35_45,"group_46_55":Group_46_55,"group_56_65":Group_56_65,"group_66_75":Group_66_75,"lost_to_followup":lost_to_followup,"group_above_75":Group_above_75,"group_below_35":Group_below_35,"total_uhid_list":total_uhid_list,"completed_uhid_list":completed_uhid_list,"incompleted_uhid_list":incompleted_uhid_list,"lost_uhid_list":lost_uhid_list}

		create_summary = database.create_measurement_summery_data(final_result)

		return "summery report created sucessfully"
	except Exception as e:
		print("e1:",e)
		return "unable to create summary report"


#upload ota files
@service_url.route("/upload/otafiles", methods=['POST'])
@account
def upload_otafiles():
	try:
		if request.method == 'POST':

			if 'file' not in request.files:
				return jsonify({"success":0,"message":"no file part"})
 
			file = request.files['file']
			if file:	
				if file.filename == '':
					return jsonify({"success":0,"message":"no selected file"})

				if not request.form.get('folder_name'):
					return jsonify({"success":0,"message":"folder_name is missing"})

				if not request.form.get('version'):
					return jsonify({"success":0,"message":"version is missing"})

				version = request.form.get('version')
				folder_name = request.form.get('folder_name')
				for i in request.files.getlist('file'):

					# directory_name = 'F:/Office Work/Helyxon/Environment/PPG/' + folder_name + '/'
					directory_name = '/var/www/html/ppg/otafiles/' + folder_name + '/'

					if not os.path.isdir(directory_name):
						create_dir = os.makedirs(directory_name, exist_ok=True)

					save_path = directory_name + i.filename
					file.save(save_path)

				if database.check_otafile(folder_name) == False :
					create_data = database.create_otafile({"id":str(uuid.uuid4()),"created_at":datetime.now(), "modified_at":datetime.now(), "folder_name":folder_name, "version":version, "is_active":True})
			else:
				return jsonify({"success":0,"message":"no selected file"})

			return jsonify({"success":1,"message":"uploaded sucessfully"})

	except Exception as e:
		print("ee:",e)
		return jsonify({"success":0,"message":"unable to upload"})



#upload ota files
@service_url.route("/upload/otafiles/trail", methods=['POST'])
# @account
def upload_otafiles_trail():
	try:
		if request.method == 'POST':

			file = request.files['file']
			if file:
				if not file :
					return jsonify({"success":0,"message":"no selected file"})

				if not request.form.get('folder_name'):
					return jsonify({"success":0,"message":"folder_name is missing"})

				if not request.form.get('version'):
					return jsonify({"success":0,"message":"version is missing"})

				version = request.form.get('version')
				folder_name = request.form.get('folder_name')
				ota_id = request.form.get('id')
				for i in request.files.getlist('file'):

					# directory_name = 'F:/Office Work/Helyxon/Environment/PPG/' + folder_name + '/'
					directory_name = '/var/www/html/ppg/otafiles/' + folder_name + '/'

					if not os.path.isdir(directory_name):
						create_dir = os.makedirs(directory_name, exist_ok=True)

					save_path = directory_name + i.filename
					file.save(save_path)

				if database.check_otafile(folder_name) == False :
					create_data = database.create_otafile({"id":ota_id,"created_at":datetime.now(), "modified_at":datetime.now(), "folder_name":folder_name, "version":version, "is_active":True})
			else:
				return jsonify({"success":0,"message":"no selected file"})

			return jsonify({"success":1,"message":"uploaded sucessfully"})

	except Exception as e:
		print("ee:",e)
		return jsonify({"success":0,"message":"unable to upload"})



#get ota files
@service_url.route("/get/otafiles", methods=['GET'])
@account
def get_otafiles():
	try:
		file_type=int(request.args.get('file_type',1))
		folder_name=request.args.get('folder_name',None)

		if file_type == 0: #get specified filed

			try:
				# file_path = 'F:/Office Work/Helyxon/Environment/PPG/' + folder_name 
				file_path = '/var/www/html/ppg/otafiles/' + folder_name
				cloud_url = '/ppg/otafiles/' + folder_name
				file_path_list = os.listdir(file_path)
			except:
				return jsonify({"success": 0, "message": "enter valid folder_name "})

			get_data = database.get_otafile(folder_name)
			final_data=[]
			for i in file_path_list:
				final_data.append(cloud_url+'/'+i)

		else: #get latest files only
			get_data = database.get_latest_otafile()
			del(get_data[0]['_id'])
			# file_path = 'F:/Office Work/Helyxon/Environment/PPG/' + folder_name 
			file_path = '/var/www/html/ppg/otafiles/' + get_data[0]['folder_name']
			cloud_url = '/ppg/otafiles/' + get_data[0]['folder_name']
			file_path_list = os.listdir(file_path)
			
			final_data=[]
			for i in file_path_list:
				final_data.append(cloud_url+'/'+i)
		
		final_json={"ota_data":get_data,"file_path":final_data}
		return jsonify({"success": 1, "message": final_json})

	except Exception as e:
		print("ee:", e)
		return jsonify({"success": 0, "message": "unable to get file"})

#get ota files list
@service_url.route("/get/otafiles/list", methods=['GET'])
@account
def get_otafiles_list():
	try:
		get_data = database.get_latest_otafile_list()
		final_data=[]
		for i in get_data:
			del(i['_id'])

		return jsonify({"success": 1, "message": get_data})

	except Exception as e:
		print("ee:", e)
		return jsonify({"success": 0, "message": "unable to get file"})

#create_patient_  bp using c-library models
@service_url.route("/estimate/patient/clib/bp", methods=['POST'])
@account
def estimate_patient_clib_bp():
	try:
		if request.method == 'POST':

			if 'file' not in request.files:
				return jsonify({"success":0,"message":"no file part"})

			file = request.files['file']

			if file.filename == '':
				return jsonify({"success":1,"message":"no selected file"})
			
			if file:
				# save_path = 'F:/Office Work/Helyxon/Environment/PPG/C-Library/exec/pre_denoise/' + file.filename
				save_path = '/var/www/html/ppg/exec/pre_denoise/' + file.filename
				print("save_path:",save_path)
				file.save(save_path)

			get_clib = database.get_ppg_cllib_data()

			print("get_clib:",get_clib)

			sampling_frequency= str(get_clib[0]['samplingf'])

			record_name= request.form.get("record_name",None)
			# sampling_frequency= request.form.get("sampling_frequency",100)
			analysis_flag= request.form.get("analysis_flag",2)
			data_duration= request.form.get("data_duration",10)
			stitch_flag= int(request.form.get("stitch_flag",0))
			app_version= request.form.get("app_version",'1.0.2.64')
			app_version = version.parse(app_version)
			version_to_check = version.parse('1.0.2.64')

			print("record_name:",record_name)
			print("sampling_frequency:",sampling_frequency)
			print("analysis_flag:",analysis_flag)
			print("data_duration:",data_duration)
			
			print("stitch_flag:",stitch_flag)
			print("app_version:",app_version)
			print("version_to_check:",version_to_check)

			# Set the LD_LIBRARY_PATH environment variable
			set_library = os.environ['LD_LIBRARY_PATH'] = '/home/PPG-Compute/PPG-Python/ppg/C-Library/exec/'

			print("set_library:",set_library)
			
			if app_version <= version_to_check: #old version
				print("old version")

				de_noise_flag= int(request.form.get("de_noise_flag",0))
				print("de_noise_flag:",de_noise_flag)
				command = ['/home/PPG-Python/ppg/C-Library/exec/libPPG_V1.2.2S', '/var/www/html/ppg/exec/pre_denoise/'+str(file.filename), '/var/www/html/ppg/exec/post_denoise/', str(record_name), str(sampling_frequency), str(analysis_flag), str(data_duration), str(de_noise_flag), str(stitch_flag)]

			else: #new version for new clib
				print("new version")

				de_noise_flag= int(request.form.get("de_noise_flag",1))
				print("de_noise_flag:",de_noise_flag)
				normalization_technique= int(request.form.get("normalization_technique",1))
				command = ['/home/PPG-Compute/PPG-Python/ppg/C-Library/exec/libPPG_V1.2.3S', '/var/www/html/ppg/exec/pre_denoise/'+str(file.filename), '/var/www/html/ppg/exec/post_denoise/', str(record_name), str(sampling_frequency), str(analysis_flag), str(data_duration), str(de_noise_flag), str(stitch_flag), str(normalization_technique)]

			# command = ['/home/PPG-Python/ppg/C-Library/exec/libPPG_V1.2.3S', '/var/www/html/ppg/exec/pre_denoise/'+str(file.filename), '/var/www/html/ppg/exec/post_denoise/', str(record_name), str(sampling_frequency), str(analysis_flag), str(data_duration), str(de_noise_flag), str(stitch_flag),str(normalization_technique)]

			print("command:",command)

			result = subprocess.run(command, capture_output=True, text=True)

			denoise_json_file = '/var/www/html/ppg/exec/post_denoise/'+record_name+'_RecSession.json'
			denoise_json= '/ppg/exec/post_denoise/'+record_name+'_RecSession.json'
			denoise_csv= '/ppg/exec/post_denoise/'+record_name+'_DenoiseData.csv'


			print("denoise_json_file:",denoise_json_file)
			print("denoise_json:",denoise_json)
			print("denoise_csv:",denoise_csv)
			
			with open(denoise_json_file, 'r') as denoise_file:
				data = json.load(denoise_file)
				
			denoise_data = {"csv_file":denoise_csv,"json_file":denoise_json,"json_data":data}

			print("denoise_data:",denoise_data)
			return jsonify({"success":1,"message":denoise_data})

	except Exception as e:
		print("ee:",e)
		return jsonify({"success":0,"message":"unable to estimate"})


#create_patient_  bp using c-library models
@service_url.route("/estimate/patient/clib/bp/dump/", methods=['POST'])
@account
def estimate_patient_clib_bp_dump():
	try:
		if request.method == 'POST':

			get_dump_data = database.get_patient_measurement_dump()
			success_count=0
			fail_count=0

			for i in get_dump_data:

				source_path = '/home/PPG-Python/ppg_files/csv/'+str(i['ppg_file']) #+'.csv'

				try:
					df = pd.read_csv(source_path)
					record_count = len(df)
					# print("record_count:",record_count)
					if int(record_count) == 1999:
						pass
					else:
						continue
				except:
					continue

				destination_folder = '/var/www/html/ppg/exec/pre_denoise/'
				destination_path = os.path.join(destination_folder, os.path.basename(source_path) + '.csv')
				# Check if the source file exists before attempting to copy
				if os.path.exists(source_path):
					# Copy the file
					shutil.copy(source_path, destination_path)
					print("Source file copied")
				else:
					print("Source file does not exist")

				get_demo_data = database.get_patient_demographics_dump(i['patient_profile_id'])
				record_name= get_demo_data[0]['first_name'].replace(" ", "")+"_"+"CLib_DenoiseData"+"_"+str(int(time.time()))#+".csv"

				sampling_frequency='100.0'
				analysis_flag= '2.0'
				data_duration= '20.0'
				de_noise_flag= '0.0'
				stitch_flag= '0.0'

				# Set the LD_LIBRARY_PATH environment variable
				set_library = os.environ['LD_LIBRARY_PATH'] = '/home/PPG-Python/ppg/C-Library/exec/'	
				command = ['/home/PPG-Python/ppg/C-Library/exec/libPPG_V1.2.2.1S', '/var/www/html/ppg/exec/pre_denoise/'+str(i['ppg_file'])+'.csv', '/var/www/html/ppg/exec/post_denoise/', str(record_name), sampling_frequency, analysis_flag, data_duration, de_noise_flag,stitch_flag]

				result = subprocess.run(command, capture_output=True, text=True)

				denoise_json_file = '/var/www/html/ppg/exec/post_denoise/'+record_name+'_RecSession.json'
				denoise_json= '/ppg/exec/post_denoise/'+record_name+'_RecSession.json'
				denoise_csv= '/ppg/exec/post_denoise/'+record_name+'_DenoiseData.csv'
				try:

					with open(denoise_json_file, 'r') as denoise_file:
						data = json.load(denoise_file)

					denoise_data = {"csv_file":denoise_csv,"json_file":denoise_json,"json_data":data}
					input_data = {"id":i['id'],"patient_profile_id":i['patient_profile_id'],"clibbpsys":data['eSBP'], "clibbpdia":data['eDBP'],"clib_jsonfile":str(denoise_json),"clib_ppgfile":str(denoise_csv)}

					update_dump = database.update_patient_measurement_dump(input_data)
					success_count+=1

				except Exception as e:
					fail_count+=1
					print("ee exp:",e)

			return jsonify({"success":1,"message":"successfully loaded"})

	except Exception as e:
		print("ee:",e)
		return jsonify({"success":0,"message":"unable to estimate"})


#get ota files list
@service_url.route("/generate/secrect/tokens", methods=['GET'])
@account
def generate_secrect_keys():
	try:
		get_data = generate_secrect_keys()
		return jsonify({"success": 1, "message": get_data})
	except Exception as e:
		print("ee:", e)
		return jsonify({"success": 0, "message": "unable to generate"})

# generate secrect public and private keys to encrypt raw data
def generate_secrect_keys():
	try:
		generate_sender_secrect = fidelius.getEcdhKeyMaterial() #generate security keys
		generate_receiver_secrect = fidelius.getEcdhKeyMaterial() #generate security keys
		current_time = datetime.now()
		security_keys = {"id":str(uuid.uuid4()), "created_at":current_time, "modified_at":current_time,"sender_secrect":generate_sender_secrect,"receiver_secrect":generate_receiver_secrect}

		return security_keys
	except Exception as e:
		print("e5:",e)
		return jsonify({"success":0,"message":"unable to generate"})

# encrtpt raw data
def encrypt_raw_data(raw_data):
	try:
		#encrypt logic
		stringToEncrypt=raw_data
		receiver_public_key="BB4AQmFr6a7ByZxoEd9sU6indPRKL+MKwZVTIGkzvssBYNJqVQhcV45ODCZqQQh+tS9FsRwYZSL6ySkiAp2+MGc="
		receiver_nonce_key="7xniOoj1C21ZIqCDORtaER7RJ0/80VOhuJqbKj5aEyI="
		sender_private_key="Cl2LcQlT70Q32PJ7qT9ZkzEOCEkazoh9vMTXbQF5glI="
		sender_nonce="1JVXM/017O9vtwe/Y5mQjWqwM3TcCFE34O1rNZG2Exs="

		if isinstance(stringToEncrypt, dict):
			for key,stringToEncrypt  in raw_data.items():

				if key == 'created_at' or key == 'modified_at' or key == 'id' or key == 'is_active' or type(stringToEncrypt) == bool:
					continue

				if isinstance(stringToEncrypt, dict) or isinstance(stringToEncrypt, list) :
					stringToEncrypt=str(stringToEncrypt)

				Encryptdata = fidelius.Encryptor(stringToEncrypt,receiver_public_key,receiver_nonce_key,sender_private_key,sender_nonce)
				raw_data[key] = Encryptdata['encryptedData']

		elif isinstance(stringToEncrypt, str):
			Encryptdata = fidelius.Encryptor(stringToEncrypt,receiver_public_key,receiver_nonce_key,sender_private_key,sender_nonce)
			raw_data = Encryptdata['encryptedData']
		else:
			return "not valid type"

		return raw_data

	except Exception as e:
		print("encrypt err:",e)
		return jsonify({"success":0,"message":"unable to encrypt"})


#create sample api
@service_url.route("/create/sample/", methods=['POSt'])
# @account
def create_sample():
	try:
		input_json = request.get_json(force=True)
		input_json = encrypt_raw_data(input_json)
		create_data = database.create_encrtpted_data(input_json)

		return jsonify({"success":1,"message":"successfully created"})

	except Exception as e:
		print("e5:",e)
		return jsonify({"success":0,"message":"unable to create"})


# decrtpt raw data
def decrypt_raw_data(raw_data):
	try:
		#decrypt logic
		sender_public_key = "BECPsc9S1Lf9b4hi1OuBCq104Evjex2kB+S6y3ioWmwgBnYrKuZrRzCAdpu1ztrtrIYBEp2x1M6K1ARDVBP2zN4="
		receiver_nonce_key="7xniOoj1C21ZIqCDORtaER7RJ0/80VOhuJqbKj5aEyI="
		receiver_private_key="CijkFOSsK1Tv6rAZspWJ++CEwB5SUsA7sqhKNe2vsVQ="
		sender_nonce="1JVXM/017O9vtwe/Y5mQjWqwM3TcCFE34O1rNZG2Exs="

		if isinstance(raw_data, dict): 

			for key, encryptedData in raw_data.items():
				if key == 'created_at' or key == 'modified_at' or key == 'id' or key == 'is_active' or type(encryptedData) == bool:
					continue
				Decryptdata = fidelius.Decryptor(encryptedData, receiver_nonce_key, sender_nonce, receiver_private_key, sender_public_key)
				raw_data[key] = Decryptdata['decryptedData']

		elif isinstance(raw_data, str):
			Decryptdata = fidelius.Decryptor(encryptedData, receiver_nonce_key, sender_nonce, receiver_private_key, sender_public_key)
			raw_data = Decryptdata['decryptedData']

		else:
			return "not valid type"

		return raw_data

	except Exception as e:
		print("decrypt err:",e)
		return jsonify({"success":0,"message":"unable to decrypt"})

#get sample api
@service_url.route("/get/sample/", methods=['GET'])
# @account
def get_sample():
	try:
		name=request.args.get('name',None)
		name = encrypt_raw_data(name)
		get_encrypted=database.get_encrtpted_data(name)
		decrypted_data=decrypt_raw_data(get_encrypted[0])
		return jsonify({"success":1,"message":get_encrypted})

	except Exception as e:
		print("e5:",e)
		return jsonify({"success":0,"message":"unable to get"})


@service_url.route('/log', methods=['POST'])
def create_log():
	data = request.get_json()
	if data:
		log_entry = {
			'priority': data.get('priority'),
			'tag': data.get('tag'),
			'message': data.get('message'),
			'timestamp': datetime.utcnow()  # Add timestamp for each log
		}

		# Insert log into MongoDB
		create_record = database.create_logs_data(log_entry)
		return jsonify({"message": "Log stored successfully"}), 201
	else:
		return jsonify({"message": "Invalid data"}), 400

@service_url.route('/logs/dump', methods=['GET'])
def get_logs_dump():

	logs = database.get_logs_dupmdata(None)
	log_list = []
	for log in logs:
		log['_id'] = str(log['_id'])  # Convert ObjectId to string for JSON compatibility
		log_list.append(log)
	return jsonify(log_list)


@service_url.route('/logs', methods=['GET'])
def get_logs():
	priority = request.args.get('priority')
	tag = request.args.get('tag')

	query = {}
	if priority:
		query['priority'] = int(priority)
	if tag:
		query['tag'] = tag

	logs = database.get_logs_data(query)
	log_list = []

	for log in logs:
		log['_id'] = str(log['_id'])
		log_list.append(log)
	return jsonify(log_list)
