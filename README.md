# PPG-Python

PPG-Python is a Flask application for processing and analyzing PPG (Photoplethysmography) data. It provides a interface for visualizing and extracting insights from PPG signals and patient data.

## Features

- Upload PPG data files in CSV format.
- Visualize PPG signals in real-time from PPG Measurements, Calibrations and Vitals .
- Perform data processing and analysis on PPG data.
- Extract heart rate and other relevant metrics from PPG signals.
- Export processed data and analysis results.


## Installation

1. Clone the repository:

    ```
    git clone https://github.com/Helyxon-Healthcare/PPG-Python.git
    ```

2. Navigate to the project directory:

    ```
    cd PPG-Python

3. Create a virtual environment using the following steps:
    - Install virtual environment: `pip install virtualenv`
    - Create a virtual environment: `virtualenv <venv_name>`
    - Activate the virtual environment: `venv\Scripts\activate`


4. Install the required dependencies:

    ```
    pip install -r requirements.txt
    
    ```

5. Code:

    5.1 Create init.py file for server configuration and blueprint
    
        This file is responsible for configuring the server and registering blueprints.
        It should be placed in the root directory of your project.

        Example usage:

        from flask import Flask

        app = Flask(__name__)

        Import and register blueprints
        from service import service
        app.register_blueprint(service.service_url, url_prefix='/service')

        if __name__ == '__main__':
            app.run()



    5.2 This file is responsible for creating the service.py file which contains the API logics, views, and URL routers.
    
        The service.py file is an essential component of the PPG-Python project, as it handles the business logic and routing for the API endpoints.
        
        It is recommended to review and update this file whenever changes are made to the API requirements or functionality.
        
        @service_url.route("/")
        def home():
            return "Successfully runnig!"
    

    5.3 This code snippet is responsible for creating the `datastore.py` file, which contains the necessary logic and functions for working with MongoDB collections. It imports the `MongoClient` class from the `pymongo` module.

        Usage:
        - Import the `datastore` module in your Python script.
        - Create an instance of the `MongoClient` class to establish a connection with the MongoDB server.
        - Use the provided functions and methods to interact with the MongoDB collections.

        Example:
        from pymongo import MongoClient
        import datastore

        # Create a MongoDB client
        client = MongoClient()

        # Use the datastore functions to perform operations on MongoDB collections
        datastore.create_collection(client, 'my_collection')
        datastore.insert_document(client, 'my_collection', {'name': 'John Doe'})

        Note: Make sure to install the `pymongo` module before using this code.
        """
        create datastore.py file for mongodb collections and logics (from pymongo import MongoClient)
        create 


## Usage

1. Start the Flask application:

    ```
    python app.py or flask run --host 0.0.0.0
    ```

2. Open API testing tool (postman) and go to `http://localhost:5000`.

3. Upload your PPG data file in CSV format.

4. Explore the visualizations and analysis options provided by the application.



