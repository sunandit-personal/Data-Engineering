import subprocess
import time
import os

def wait_for_postgres(host, max_retries=5, delay_seconds=5):
    """Wait for PostgreSQL to become available."""
    retries = 0
    while retries < max_retries:
        try:
            result = subprocess.run(
                ["pg_isready", "-h", host], check=True, capture_output=True, text=True)
            if "accepting connections" in result.stdout:
                print("Successfully connected to PostgreSQL!")
                return True
        except subprocess.CalledProcessError as e:
            print(f"Error connecting to PostgreSQL: {e}")
            retries += 1
            print(
                f"Retrying in {delay_seconds} seconds... (Attempt {retries}/{max_retries})")
            time.sleep(delay_seconds)
    print("Max retries reached. Exiting.")
    return False


# Use the function before running the ELT process
if not wait_for_postgres(host="source_postgres"):
    exit(1)

print("Starting ELT script...")

# Configuration for the source PostgreSQL database
source_config = {
    'dbname': 'source_etl_db',
    'user': 'postgres',
    'password': 'sunandit2018',
    # Use the service name from docker-compose as the hostname
    'host': 'source_postgres'
}

# Configuration for the destination PostgreSQL database
destination_config = {
    'dbname': 'target_etl_db',
    'user': 'postgres',
    'password': 'sunandit2018',
    # Use the service name from docker-compose as the hostname
    'host': 'target_postgres'
}

# Use pg_dump to dump the source database to a SQL file
dump_command = [
    'pg_dump',
    '-h', source_config['host'],
    '-U', source_config['user'],
    '-d', source_config['dbname'],
    '-f', 'data_dump.sql',
    '-w'
]

# Set the PGPASSWORD environment variable to avoid password prompt
subprocess_source_db_env = os.environ.copy()
# subprocess_source_db_env = dict(PGPASSWORD=source_config['password'])
subprocess_source_db_env["PGPASSWORD"] = source_config['password']

# Execute the dump command
# subprocess.run(dump_command, env=subprocess_source_db_env, check=True)
print("Giving database initialization scripts a moment to finish...")
time.sleep(5)

print("Executing dump command...")
result = subprocess.run(
    dump_command,
    env=subprocess_source_db_env,
    capture_output=True,
    text=True
)

if result.returncode != 0:
    print("\n❌ --- PG_DUMP ERROR LOGS --- ❌")
    print(result.stderr)
    print("---------------------------------\n")
    exit(1)

print("Dump successful!")

# Use psql to load the dumped SQL file into the destination database
load_command = [
    'psql',
    '-h', destination_config['host'],
    '-U', destination_config['user'],
    '-d', destination_config['dbname'],
    '-a', '-f', 'data_dump.sql'
]

# Set the PGPASSWORD environment variable for the destination database
subprocess_target_db_env = os.environ.copy()
subprocess_target_db_env["PGPASSWORD"] = source_config['password']

# Execute the load command
subprocess.run(load_command, env=subprocess_target_db_env, check=True)

print("Ending ELT script...")