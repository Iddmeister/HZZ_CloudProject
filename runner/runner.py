import time
import pika
import json
import awkward as ak
import hzz

import random
params = pika.ConnectionParameters("rabbitmq")

retry_delay = 3
attempts = 10
connection = None

VOLUME_PATH = "results"
#Inside Volume
OUTPUT_PATH = "output"

# connection = pika.BlockingConnection(params)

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

def dummy_calculation(tag, calc_time, fail):

    try:

        print(f"Recieved Dummy Calculation: {tag}")

        time.sleep(calc_time)

        if fail:
            failed_calculation("Dummy Fail", tag)
        else:
            finished_calculation("dummy", ak.Array([{"dummy1":0.0, "dummy2":0.0}, {"dummy1":1.0, "dummy2":3.0}]), tag)

    except Exception as e:
        failed_calculation(e, tag)



def recieved_calculation(channel, method, properties, body):

    data = json.loads(body)
    calculation_tag = data["calculation_tag"]


    sample_type = data["sample_type"]
    sample_file = data["sample_file"]
    start_frac = data["start_frac"]
    end_frac = data["end_frac"]


    if sample_type == "dummy":

        fail = False
        calc_time = 1.0

        if "time" in data:
            calc_time = data["time"]

        if "fail" in data:
            fail = data["fail"]

        dummy_calculation(calculation_tag, calc_time, fail)
        return
    

    print(f"Recieved Calculation: {calculation_tag}")

    print(f"{sample_type}, {sample_file}, {start_frac}, {end_frac}")

    try:

        ## Wait a random amount of time to avoid requesting data at the same time as another runner
        ## This should mitigate too many request errors from the CERN database
        delay = random.uniform(0.0, 1.2)
        print(f"Delaying by {delay} s")
        time.sleep(delay)

        sample_data = hzz.calculate(sample_type, sample_file, start_frac, end_frac)

        finished_calculation(sample_data, calculation_tag, channel, method)

    except Exception as error:

        failed_calculation(error, calculation_tag, channel, method) 


def failed_calculation(error, calculation_tag, channel, method):

    print(f"Calculation failed: {error}")

    channel.basic_nack(delivery_tag=method.delivery_tag, requeue=True)

    try:

        data = json.dumps({
            #Assumes sample_file is unique - may not be true
            "calculation_tag":calculation_tag,
            "state":"failed",
            "error":str(error),
        })

        channel.basic_publish(exchange="", routing_key="out_queue", body=data)

    except Exception as e:

        print(f"Failed to report failure: {e}")



def finished_calculation(sample_data, calculation_tag, channel, method):
    print("Finished Calculation")

    # Should recieve hash from host
    # Assumes sample_file is unique - should change
    filename = f"output_{calculation_tag}.json"

    try:

        save_data(sample_data, filename)

        data = json.dumps({
            #Assumes sample_file is unique - may not be true
            "calculation_tag":calculation_tag,
            "state":"finished",
        })

        channel.basic_ack(delivery_tag=method.delivery_tag)

        channel.basic_publish(exchange="", routing_key="out_queue", body=data)
        print("Sending to spawner")

    except Exception as e:

        channel.basic_nack(delivery_tag=method.delivery_tag, requeue=True)

        print(f"Error saving result data:\n {e}")


def save_data(data, filename):

    print("Saving Data")

    ak.to_json(data, file=f"{VOLUME_PATH}/{OUTPUT_PATH}/{filename}")

    print(f"Saved result data to {filename}")

#Only hold a single calculation at a time
channel.basic_qos(prefetch_count=1)

channel.queue_declare(queue="calc_queue", durable=True)
channel.queue_declare(queue="out_queue", durable=True)

channel.basic_consume(queue="calc_queue", auto_ack=False, on_message_callback=recieved_calculation)


# frames.append(ak.concatenate(sample_data))

# all_data[sample_type] = ak.concatenate(frames) # dictionary entry is concatenated awkward arrays

while True:
    pass