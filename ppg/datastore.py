from pymongo import MongoClient
#config for the Mongodb
client = MongoClient("mongodb://localhost:27017/")

def create_patient_demographics(input_data):
	db_name = 'ppg'
	collection_name = 'ppg_patient_demographics'
	db = client[db_name]
	collection = db[collection_name]
	create_record = collection.insert_one(input_data)
	return 'success'

def get_patient_demographics(uhid,phone_number):
	dbname = 'ppg'
	collection_name = 'ppg_patient_demographics'
	db = client[dbname]
	collection = db[collection_name]

	if uhid != None:
		search_query = {"uhid":uhid, "is_active":True}
	else:
		search_query = {"phone_number":phone_number, "is_active":True}

	report_data = collection.find(search_query,{'_id':0})
	arr_data = []
	for x in report_data:
		arr_data.append(x)

	return arr_data

def check_patient_demographics(uhid,phone_number):
	dbname = 'ppg'
	collection_name = 'ppg_patient_demographics'
	db = client[dbname]
	collection = db[collection_name]

	if uhid != None:
		search_query = {"uhid":uhid, "is_active":True}
	else:
		search_query = {"phone_number":phone_number, "is_active":True}

	result = collection.find(search_query,{'_id':0})

	is_Found = 0
	for i in result:
		is_Found = 1

	return is_Found


def update_patient_demographics(input_data):
	dbname = 'ppg'
	collection_name = 'ppg_patient_demographics'
	db = client[dbname]
	collection = db[collection_name]

	search_query = {"id":input_data["id"]}
	newValues = {"$set": {"modified_at":input_data['modified_at'], "first_name":input_data['first_name'], "last_name":str(input_data['last_name']), "phone_number":str(input_data['phone_number']), "email":str(input_data['email']), "gender":str(input_data['gender']), "dob":str(input_data['dob']),"age_in_days":input_data['age_in_days'],"avatar": input_data['avatar'],"user_name": input_data['user_name']}}

	result = collection.update_one(search_query,newValues)

	if result.matched_count > 0:
		status = 1  #document updated
	else:
		status = 0  #no matching document found

	return status


def create_operator_demographics(input_data):
	db_name = 'ppg'
	collection_name = 'ppg_operator_demographics'
	db = client[db_name]
	collection = db[collection_name]
	create_record = collection.insert_one(input_data)
	return 'success'

def get_operator_demographics(user_name,phone_number):
	dbname = 'ppg'
	collection_name = 'ppg_operator_demographics'
	db = client[dbname]
	collection = db[collection_name]

	if user_name != None:
		search_query = {"user_name":user_name.lower(), "is_active":True}
	else:
		search_query = {"phone_number":phone_number, "is_active":True}

	profile_data = collection.find(search_query,{'_id':0})
	
	arr_data = []
	for x in profile_data:
		arr_data.append(x)

	return arr_data

	return 'success'

def check_operator_demographics(user_name,phone_number):
	dbname = 'ppg'
	collection_name = 'ppg_operator_demographics'
	db = client[dbname]
	collection = db[collection_name]

	if user_name != None:
		search_query = {"user_name":user_name.lower(), "is_active":True}
	else:
		search_query = {"phone_number":phone_number, "is_active":True}

	result = collection.find(search_query,{'_id':0})

	is_Found = 0
	for i in result:
		is_Found = 1

	return is_Found


def update_operator_demographics(input_data):
	dbname = 'ppg'
	collection_name = 'ppg_operator_demographics'
	db = client[dbname]
	collection = db[collection_name]

	search_query = {"id":input_data["id"],"user_name":(input_data["user_name"]).lower()}
	newValues = {"$set": {"modified_at":input_data['modified_at'], "first_name":input_data['first_name'], "last_name":str(input_data['last_name']), "phone_number":str(input_data['phone_number']), "email":str(input_data['email']), "gender":str(input_data['gender']), "dob":str(input_data['dob']), "avatar": input_data['avatar'], "department": input_data['department'] }}

	result = collection.update_one(search_query,newValues)

	if result.matched_count > 0:
		status = 1  #document updated
	else:
		status = 0  #no matching document found

	return status


def update_operator_profileusername(input_data):
	dbname = 'ppg'
	collection_name = 'ppg_operator_demographics'
	db = client[dbname]
	collection = db[collection_name]

	search_query = {"id":input_data["id"],"user_name":input_data['old_user_name'] }
	newValues = {"$set": {"modified_at":input_data['modified_at'], "user_name":input_data['new_user_name'] }}

	result = collection.update_one(search_query,newValues)

	if result.matched_count > 0:
		status = 1  #document updated
	else:
		status = 0  #no matching document found

	return status

def store_operator_credentials(input_data):
	db_name = 'ppg'
	collection_name = 'ppg_operator_credentials'
	db = client[db_name]
	collection = db[collection_name]
	create_record = collection.insert_one(input_data)
	return 'success'

def update_operator_name(input_data):
	db_name = 'ppg'
	collection_name = 'ppg_operator_credentials'
	db = client[db_name]
	collection = db[collection_name]

	search_query = {"operator_profile_id":input_data['id'],"user_name":input_data['old_user_name'] }
	newValues = {"$set": {"user_name":input_data['new_user_name'] }}

	result = collection.update_one(search_query,newValues)

	if result.matched_count > 0:
		status = 1  #document updated
	else:
		status = 0  #no matching document found

	return status


def validate_operator_credentials(user_name,password):
	db_name = 'ppg'
	collection_name = 'ppg_operator_credentials'
	db = client[db_name]
	collection = db[collection_name]
	search_query = {"user_name":user_name, "password":password}

	result = collection.find(search_query,{'_id':0})
	
	is_Found = 0
	for i in result:
		is_Found = 1

	return is_Found

def save_operator_login_details(input_data):
	db_name = 'ppg'
	collection_name = 'ppg_operator_login'
	db = client[db_name]
	collection = db[collection_name]
	create_record = collection.insert_one(input_data)
	return 'success'

