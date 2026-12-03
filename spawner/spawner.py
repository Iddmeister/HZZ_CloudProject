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

params = pika.ConnectionParameters("rabbitmq")

retry_delay = 3
attempts = 10
connection = None

VOLUME_PATH = "results"

HISTORY_FILE = "history.csv"

history = None

try:
    print(f"Reading History File at {VOLUME_PATH}/{HISTORY_FILE}")

    history = pd.read_csv(f"{VOLUME_PATH}/{HISTORY_FILE}", index_col="key")

    print("Successfully read history")

except Exception as e:

    print("Failed to read history, creating")

    history = pd.DataFrame(data={
        "key":[],
        "state":[],
        "input_file":[],
        "output_file":[],
        "sample_type":[],
        "start_frac":[],
        "end_frac":[],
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

    file_string = f"{file}_{start_frac}"

    key = hashlib.sha1(file_string.encode()).hexdigest()

    return key


def queue_calculation(sample_type, sample_file, start_frac, end_frac):

    global history

    calculation_tag = generate_key(sample_file, start_frac)

    if calculation_tag in history.index:
        if history.loc[calculation_tag]["state"] == "finished":
            print(f"Already calculated {sample_file}, skipping")
            return False


    data = json.dumps({
        "sample_type":sample_type,
        "sample_file":sample_file,
        "start_frac":start_frac,
        "end_frac":end_frac,
        #Assumes sample_file is unique - may not be true
        "calculation_tag":calculation_tag,
    })

    print(f"Queuing: {calculation_tag}")


    history.loc[calculation_tag] = ["queued", sample_file, f"output_{calculation_tag}.json", sample_type, start_frac, end_frac]
    save_history()

    channel.basic_publish(exchange="", routing_key="calc_queue", body=data)

    return True


def finished_calculation(channel, method, properties, body):
    data = json.loads(body)
    calculation_tag = data["calculation_tag"]
    print(f"Calculation finished: {calculation_tag}")

    global history

    try:

        history.at[calculation_tag, "state"] = "finished"

        save_history()

    except Exception as e:
        print(f"Error occurred updating history:\n {e}")


def save_history():
    print("Saving History")
    global history
    # print(history)
    history.to_csv(f"{VOLUME_PATH}/{HISTORY_FILE}")

channel.basic_consume(queue="out_queue", auto_ack=True, on_message_callback=finished_calculation)


print("Retrieving and  Building Dataset")
all_samples = hzz.build_dataset()
print("Dataset Built")

file_index = 0

finished = False

# Loop over all samples, alternating between sample types

while not finished:

    finished = True

    for sample_type in all_samples:

        files = all_samples[sample_type]["list"]

        if file_index < len(files):
            queue_calculation(sample_type, files[file_index], 0, 1)
            finished = False

    file_index += 1


# for sample_type in all_samples:

#     total_samples = len(all_samples[sample_type]["list"])

#     files = all_samples[sample_type]["list"]

#     for file in files:
#         queue_calculation(sample_type, file, 0, 1)


while True:
    pass
