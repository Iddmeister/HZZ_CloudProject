#!/usr/bin/env python
import pika
import time
import json
import hzz
import sys
import os.path
import pandas as pd
import hashlib
import numpy as np

params = pika.ConnectionParameters("rabbitmq")

retry_delay = 3
attempts = 10
connection = None

VOLUME_PATH = "results"

HISTORY_FILE = "history.csv"

# The maximum number of entries to stream from ATLAS on each worker
MAX_ENTRIES = 2000
# Fraction of each file to process
FRACTION = 1.0

history = None

# Read history from volume. If one exists then load it into memory

try:
    print(f"Reading History File at {VOLUME_PATH}/{HISTORY_FILE}")

    history = pd.read_csv(f"{VOLUME_PATH}/{HISTORY_FILE}", index_col="key")

    print("Successfully read history")

except Exception as e:

    print("Failed to read history, creating")

    history = pd.DataFrame(data={
        "key":pd.Series(dtype="str"),
        "state":pd.Series(dtype="str"),
        "input_file":pd.Series(dtype="str"),
        "output_file":pd.Series(dtype="str"),
        "sample_type":pd.Series(dtype="str"),
        "start_frac":pd.Series(dtype="float"),
        "end_frac":pd.Series(dtype="float"),
    })

    history = history.set_index("key")


# Attempt to connect to rabbitmq

for attempt in range(0, attempts):

    print("Attempting to Connect")

    try:

        connection = pika.Connection(params)
        break

    except:

        if attempt == attempts-1:
            print("Failed to Connect")
            exit()

        print(f"Connection Failed, retrying in {retry_delay} Seconds")

        time.sleep(retry_delay)

print("Connected to Network")

channel = connection.channel()

channel.queue_declare("calc_queue", durable=True)
channel.queue_declare("out_queue", durable=True)

# Calculations can share files but should have unique starting fractions
def generate_key(file, start_frac):

    file_string = f"{file}_{float(start_frac)}"

    key = hashlib.sha1(file_string.encode()).hexdigest()

    return key


def queue_calculation(sample_type, sample_file, start_frac, end_frac, extra={}):

    global history

    calculation_tag = generate_key(sample_file, start_frac)


    # Skip this calculation if it is tagged as finished in the history
    if calculation_tag in history.index:
        if history.loc[calculation_tag]["state"] == "finished":
            print(f"Already calculated {sample_file}, skipping")
            return False

    data = {
        "sample_type":sample_type,
        "sample_file":sample_file,
        "start_frac":start_frac,
        "end_frac":end_frac,
        #Assumes sample_file is unique - may not be true
        "calculation_tag":calculation_tag,
    }

    for key in extra:
        data[key] = extra[key]


    # Convert data to JSON string
    j_data = json.dumps(data)

    # print(f"Queuing: {calculation_tag}")

    # Add the calculation to the history, tagged as queued
    history.loc[calculation_tag] = ["queued", sample_file, f"output_{calculation_tag}.json", sample_type, start_frac, end_frac]
    save_history()

    channel.basic_publish(exchange="", routing_key="calc_queue", body=j_data)

    return True



def calculation_stopped(channel, method, properties, body):

    data = json.loads(body)
    calculation_tag = data["calculation_tag"]
    state = data["state"]

    match state:

        case "finished":
            finished_calculation(calculation_tag)

        case "failed":
            failed_calculation(calculation_tag, data["error"])

def failed_calculation(calculation_tag, error):

    print(f"!! Calculation failed: {calculation_tag}")


def finished_calculation(calculation_tag):

    print(f"Calculation finished: {calculation_tag}")

    global history

    try:

        # Tag the calculation as finished in history so it is not requeued
        history.at[calculation_tag, "state"] = "finished"

        save_history()

    except Exception as e:
        print(f"Error occurred updating history:\n {e}")


def save_history():
    # print("Saving History")
    global history
    history.to_csv(f"{VOLUME_PATH}/{HISTORY_FILE}")

channel.basic_consume(queue="out_queue", auto_ack=True, on_message_callback=calculation_stopped)


print("Retrieving and  Building Dataset")
all_samples = hzz.build_dataset()
print("Dataset Built")

file_index = 0

finished = False


dummy = False


if dummy:

    # Queue dummy calculations that can fail on purpose
    # This is for testing only

    for d in range(10):

        queue_calculation("dummy", f"dummy_{d}", 0, 0, {"time":1.5, "fail":True})

else:

    # Loop through all sample types and associated data files
    # Build dictionary of information required for each calculation

    all_calculations = {}

    for sample_type in all_samples:

        all_calculations[sample_type] = []

        files = all_samples[sample_type]["list"]

        for file in files:

            num_entries = hzz.get_file_size(file)

            end_index = np.floor(float(num_entries)*FRACTION)

            current_index = 0

            # Split each file into chunks of maximum size MAX_ENTRIES
            # This ensures worker memory isn't exceeded

            while current_index < end_index:

                start_frac = float(current_index) / num_entries

                current_index = min(current_index+MAX_ENTRIES, end_index)

                end_frac = float(current_index) / num_entries

                all_calculations[sample_type].append({"sample_file":file, "start_frac":start_frac, "end_frac":end_frac})

    
    #############################
    # Queue calculations, alternating calculation type
    # This allows a results plot to be generated early rather than waiting for each sample type to be completed
    #############################

    calc_index = 0
    queue_count = 0

    while not finished:

        finished = True

        for sample_type in all_samples:


            if calc_index < len(all_calculations[sample_type]):

                calculation = all_calculations[sample_type][calc_index]
                queued = queue_calculation(sample_type, calculation["sample_file"], calculation["start_frac"], calculation["end_frac"])

                if queued:
                    queue_count += 1

                finished = False

        calc_index += 1

    print(f"Queued {queue_count} Calculations!")



while True:
    pass
