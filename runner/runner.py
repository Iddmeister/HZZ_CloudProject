import time
import pika
import json
import awkward as ak
import hzz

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




def recieved_calculation(channel, method, properties, body):

    data = json.loads(body)

    sample_type = data["sample_type"]
    sample_file = data["sample_file"]
    start_frac = data["start_frac"]
    end_frac = data["end_frac"]

    calculation_tag = data["calculation_tag"]

    print(f"Recieved Calculation: {calculation_tag}")

    print(f"{sample_type}, {sample_file}, {start_frac}, {end_frac}")

    sample_data = hzz.calculate(sample_type, sample_file, start_frac, end_frac)

    finished_calculation(sample_file, sample_data, calculation_tag)



def finished_calculation(sample_file, sample_data, calculation_tag):
    print("Finished Calculation")

    # Should recieve hash from host
    # Assumes sample_file is unique - should change
    filename = f"output_{calculation_tag}.json"

    try:

        save_data(sample_data, filename)

        data = json.dumps({
            #Assumes sample_file is unique - may not be true
            "calculation_tag":calculation_tag,
        })

        channel.basic_publish(exchange="", routing_key="out_queue", body=data)
        print("Sending to spawner")

    except Exception as e:

        print(f"Error saving result data:\n {e}")


def save_data(data, filename):

    print("Saving Data")

    ak.to_json(data, file=f"{VOLUME_PATH}/{OUTPUT_PATH}/{filename}")

    print(f"Saved result data to {filename}")



channel.queue_declare(queue="calc_queue", durable=True)
channel.queue_declare(queue="out_queue", durable=True)

channel.basic_consume(queue="calc_queue", auto_ack=True, on_message_callback=recieved_calculation)


# frames.append(ak.concatenate(sample_data))

# all_data[sample_type] = ak.concatenate(frames) # dictionary entry is concatenated awkward arrays

while True:
    pass