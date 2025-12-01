#/*
# * Licensed to the OpenAirInterface (OAI) Software Alliance under one or more
# * contributor license agreements.  See the NOTICE file distributed with
# * this work for additional information regarding copyright ownership.
# * The OpenAirInterface Software Alliance licenses this file to You under
# * the OAI Public License, Version 1.1  (the "License"); you may not use this
# * file except in compliance with the License. You may obtain a copy of the
# * License at
# *
# *      http://www.openairinterface.org/?page_id=698
# *
# * Unless required by applicable law or agreed to in writing, software
# * distributed under the License is distributed on an "AS IS" BASIS,
# * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# * See the License for the specific language governing permissions and
# * limitations under the License.
# *-------------------------------------------------------------------------------
# * For more information about the OpenAirInterface (OAI) Software Alliance:
# *      contact@openairinterface.org
# */

#/*
# * Author: Abdelkader Mekrache <abdelkader.mekrache@eurecom.fr>
# * Description: This file contains a simple CLI code.
# */

import json
import requests
import typer
from datetime import datetime
from flask import Flask, request
from influxdb import InfluxDBClient

analytics_url = 'http://oai-nwdaf-nbi-gateway/nnwdaf-analyticsinfo/v1/analytics'
subscription_url = 'http://oai-nwdaf-nbi-gateway/nnwdaf-eventssubscription/v1/subscriptions'
app = typer.Typer()
flask_app = Flask(__name__)

client = InfluxDBClient('localhost', 8086, 'nwdaf_user', 'nwdaf_password')
# client.create_database('nwdaf_db')
client.get_list_database()
client.switch_database('nwdaf_db')


# Command for analytics
@app.command()
def analytics(
    json_file: str = typer.Argument(..., help="JSON analytics request file name"),
):
    """
    Perform analytics based on the provided JSON request file.
    """
    with open(json_file) as file:
        data = json.load(file)
    # Extract parameters from JSON
    event_id = data['event-id']
    ana_req = json.dumps(data['ana-req'])
    event_filter = json.dumps(data['event-filter'])
    supported_features = json.dumps(data['supported-features'])
    tgt_ue = json.dumps(data['tgt-ue'])
    params = {
        'event-id': event_id,
        'ana-req': ana_req,
        'event-filter': event_filter,
        'supported-features': supported_features,
        'tgt-ue': tgt_ue
    }
    response = requests.get(analytics_url, params=params)
    parsed_response = json.loads(response.text)
    typer.echo(json.dumps(parsed_response, indent=4))

# Command for subscribing to events
@app.command()
def subscribe(
    subscription_file: str = typer.Argument(..., help="JSON subscription file name"),
):
    """
    Subscribe to events based on the provided JSON subscription file.
    """
    with open(subscription_file) as f:
        subscription_data = json.load(f)
    response = requests.post(subscription_url, json=subscription_data)
    # Handle response if necessary

    @flask_app.route('/notification', methods=['POST'])
    def handle_notification():
        """
        Endpoint to handle incoming notifications.
        """
        data = request.json
        notif_data = data
        typer.echo(f'\nReceived notification for event: {notif_data["event"]}')
        typer.echo(json.dumps(notif_data, indent=4))
        # json_body = ('cn_stat', {'host': 'cn_stat1'}, notif_data)
        json_payload = []
        # data = {
        #     "measurement": "stocks",
        #     "tags": {
        #         "ticker": "TSLA" 
        #         },
        #     "time": datetime.now(),
        #     "ticker": {
        #         'open': 688.37,
        #         'close': 667.93
        #     }
        # }

        ue_mob_entry = notif_data["ueMobs"][0]
        load_info = notif_data["sliceLoadLevelInfo"]  

        data = {
                "measurement": notif_data["event"],
                "tags": {
                    "data_type": "analytics"
                },
                "time": datetime.now(),
                "fields": {
                    "load_level": int(load_info["loadLevelInformation"]),
                    "num_of_ues_number": int(load_info["numOfUes"]["number"]),
                    "num_of_ues_variance": float(load_info["numOfUes"]["variance"]),
                    "num_of_pdu_number": int(load_info["numOfPduSess"]["number"]),
                    "num_of_pdu_variance": int(load_info["numOfPduSess"]["variance"]),
                    "duration": int(ue_mob_entry["duration"])
                }
            }


        data_copy = data
        data_copy["time"] = 0

        typer.echo(f'\nData sent to influx db:')
        typer.echo(json.dumps(data, indent=4))

        json_payload.append(data)
        client.write_points(json_payload)
        # ovde samo dodas gde ispisuje u terminal da i upise u influxdb
        return 'OK'

    flask_app.run(host='0.0.0.0', port=3000, debug=True)

if __name__ == '__main__':
    app()