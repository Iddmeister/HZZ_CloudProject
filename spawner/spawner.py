#!/usr/bin/env python
import pika
import time
import json
import hzz
# import atlasopenmagic as atom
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

MAX_ENTRIES = 2000
FRACTION = 0.2

history = None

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


    j_data = json.dumps(data)

    # print(f"Queuing: {calculation_tag}")

    history.loc[calculation_tag] = ["queued", sample_file, f"output_{calculation_tag}.json", sample_type, start_frac, end_frac]
    save_history()

    channel.basic_publish(exchange="", routing_key="calc_queue", body=j_data)

    return True


# def requeue_calculation(calculation_tag):

#     try:

#         data = history.loc[calculation_tag]

#         print(f"Requeuing...")

#         queue_calculation(data["sample_type"], data["input_file"], float(data["start_frac"]), float(data["end_frac"]))

#     except Exception as error:

#         print(f"Failed to requeue calculation {calculation_tag} with error: {error}")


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

    #######################
    # Requeue should happen from runner now
    #######################

    # global history

    # try:

    #     history.at[calculation_tag, "state"] = "failed"

    #     save_history()

    #     # requeue_calculation(calculation_tag)

    # except Exception as e:
    #     print(f"Error occurred updating history:\n {e}")


def finished_calculation(calculation_tag):

    print(f"Calculation finished: {calculation_tag}")

    global history

    try:

        history.at[calculation_tag, "state"] = "finished"

        save_history()

    except Exception as e:
        print(f"Error occurred updating history:\n {e}")


def save_history():
    # print("Saving History")
    global history
    # print(history)
    history.to_csv(f"{VOLUME_PATH}/{HISTORY_FILE}")

channel.basic_consume(queue="out_queue", auto_ack=True, on_message_callback=calculation_stopped)


print("Retrieving and  Building Dataset")
all_samples = hzz.build_dataset()
print("Dataset Built")

file_index = 0

finished = False


dummy = False

# Loop over all samples, alternating between sample types



if dummy:

    for d in range(10):

        queue_calculation("dummy", f"dummy_{d}", 0, 0, {"time":1.5, "fail":True})

else:

    all_calculations = {}

    for sample_type in all_samples:

        all_calculations[sample_type] = []

        files = all_samples[sample_type]["list"]

        for file in files:

            num_entries = hzz.get_file_size(file)

            end_index = np.floor(float(num_entries)*FRACTION)

            current_index = 0

            while current_index < end_index:

                start_frac = float(current_index) / num_entries

                current_index = min(current_index+MAX_ENTRIES, end_index)

                end_frac = float(current_index) / num_entries

                all_calculations[sample_type].append({"sample_file":file, "start_frac":start_frac, "end_frac":end_frac})
                # queue_calculation(sample_type, file, start_frac, end_frac)

    
    #############################
    # Queue calculations, alternating calculation type
    # This allows a results plot to be generated early rather than waiting for ech sample type to be completed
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


## Working but is in order, does not alternate between sample types
    # for sample_type in all_samples:

    #     files = all_samples[sample_type]["list"]

    #     for file in files:

    #         num_entries = hzz.get_file_size(file)

    #         end_index = np.floor(float(num_entries)*FRACTION)

    #         current_index = 0

    #         while current_index < end_index:

    #             start_frac = float(current_index) / num_entries

    #             current_index = min(current_index+MAX_ENTRIES, end_index)

    #             end_frac = float(current_index) / num_entries

    #             queue_calculation(sample_type, file, start_frac, end_frac)



    # while not finished:

    #     finished = True

    #     for sample_type in all_samples:

    #         files = all_samples[sample_type]["list"]

    #         if file_index < len(files):
    #             queue_calculation(sample_type, files[file_index], 0.1, 0.3)
    #             finished = False

    #     file_index += 1


# for sample_type in all_samples:

#     total_samples = len(all_samples[sample_type]["list"])

#     files = all_samples[sample_type]["list"]

#     for file in files:
#         queue_calculation(sample_type, file, 0, 1)


while True:
    pass
