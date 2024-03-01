from flask import Flask,request,jsonify
from flask import Blueprint
from ppg import datastore as database
import uuid
from datetime import datetime,timedelta
import hashlib

service_url = Blueprint('service_url', __name__)

@service_url.route("/")
def home():
	return "Successfully runnig!"

#create_patient_profile
@service_url.route("/create/patient/profile", methods=['POST'])
def create_patient_profile():
	try:
		input_json = request.get_json(force=True)
		current_time = datetime.now()

		if 'user_name' not in input_json:
			return jsonify({'success' : 0, 'message' : 'user_name is missing'})

		if 'phone_number' not in input_json:
			return jsonify({'success' : 0, 'message' : 'phone_number is missing'})

		check_profile=database.check_patient_demographics(input_json['uhid'],input_json['phone_number'])

		if check_profile == 0:
			input_data={"id":str(uuid.uuid4()), "created_at":current_time, "modified_at":current_time, "first_name": input_json['first_name'],"last_name": input_json['last_name'],"phone_number": input_json['phone_number'],"email": input_json['email'],"avatar": input_json['avatar'], "uhid": input_json['uhid'],"gender":(input_json['gender']).lower(),"dob":input_json['dob'],"age_in_days":input_json['age_in_days'],"user_name": input_json['user_name'],"is_active":True}
			create_data=database.create_patient_demographics(input_data)
			return jsonify({"success":1,"message":"created successfully"})
		else:
			return jsonify({"success":0,"message":"profile already exist for this uhid"})

	except Exception as e:
		print("e1:",e)
		return jsonify({"success":0,"message":"unable to create"})

#get_patient_profile
@service_url.route("/get/patient/profile", methods=['GET'])
def get_patient_profile():
	try:
		uhid=request.args.get('uhid',None)
		phone_number=request.args.get('phone_number',None)
		get_profile=database.get_patient_demographics(uhid,phone_number)
		return jsonify({"success":1,"message":get_profile})
	except Exception as e:
		print("e2:",e)
		return jsonify({"success":0,"message":"unable to get"})

#update_patient_profile
@service_url.route("/update/patient/profile", methods=['POST'])
def update_patient_profile():
	try:
		input_json = request.get_json(force=True)
		current_time = datetime.now()

		input_data={"id":input_json['id'], "modified_at":current_time, "first_name": input_json['first_name'],"last_name": input_json['last_name'], "phone_number": input_json['phone_number'],"email": input_json['email'],"avatar": input_json['avatar'], "gender":(input_json['gender']).lower(),"dob":input_json['dob'],"age_in_days":input_json['age_in_days'],"user_name": input_json['user_name']}
		update_data=database.update_patient_demographics(input_data)

		if update_data==0:
			return jsonify({"success":0,"message":"record not exist"})

		return jsonify({"success":1,"message":"updated successfully"})
	except Exception as e:
		print("e3:",e)
		return jsonify({"success":0,"message":"unable to update"})

#create_operator_profile
@service_url.route("/create/operator/profile", methods=['POST'])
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


		input_data={"id":str(uuid.uuid4()), "created_at":current_time, "modified_at":current_time, "first_name": input_json['first_name'],"last_name": input_json['last_name'],"user_name": (input_json['user_name']).lower(), "phone_number": input_json['phone_number'],"email": input_json['email'], "avatar": input_json['avatar'], "department": input_json['department'], "gender":(input_json['gender']).lower(),"dob":input_json['dob'],"is_active":True}

		create_profile=database.create_operator_demographics(input_data)

		password=encode_md5(input_json['password'])

		credentials_detils={"id":str(uuid.uuid4()), "created_at":current_time, "modified_at":current_time, "operator_profile_id":input_data['id'], "user_name":(input_json['user_name']).lower(), "password":password }

		store_credentials = database.store_operator_credentials(credentials_detils)

		profile_data = {"id":str(input_data['id']),"phone_number":str(input_json['phone_number']),"user_name":input_json['user_name']}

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
def get_operator_profile():
	try:
		user_name=request.args.get('user_name',None)
		phone_number=request.args.get('phone_number',None)
		get_profile=database.get_operator_demographics(user_name,phone_number)
		return jsonify({"success":1,"message":get_profile})
	except Exception as e:
		print("e5:",e)
		return jsonify({"success":0,"message":"unable to get"})

#update_operator_profile
@service_url.route("/update/operator/profile", methods=['POST'])
def update_operator_profile():
	try:
		input_json = request.get_json(force=True)
		current_time = datetime.now()

		input_data={"id":input_json['id'], "modified_at":current_time, "first_name": input_json['first_name'],"last_name": input_json['last_name'],"user_name":input_json['user_name'], "phone_number": input_json['phone_number'],"email": input_json['email'], "avatar": input_json['avatar'], "department": input_json['department'], "gender":(input_json['gender']).lower(),"dob":input_json['dob']}

		update_data=database.update_operator_demographics(input_data)
		return jsonify({"success":1,"message":"updated successfully"})
	except Exception as e:
		print("e6:",e)
		return jsonify({"success":0,"message":"unable to update"})

#update_operator_profile
@service_url.route("/update/operator/username", methods=['POST'])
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

#validate_operator_profile
@service_url.route("/validate/operator/profile", methods=['POST'])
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

		return jsonify({"success":1,"message":"loggedin successfully"})
	except Exception as e:
		print("e9:",e)
		return jsonify({"success":0,"message":"unable to login"})
