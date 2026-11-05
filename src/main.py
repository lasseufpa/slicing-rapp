#  ============LICENSE_START===============================================
#  Copyright (C) 2025 OpenInfra Foundation Europe. All rights reserved.
#  ========================================================================
#  Licensed under the Apache License, Version 2.0 (the "License");
#  you may not use this file except in compliance with the License.
#  You may obtain a copy of the License at
#
#       http://www.apache.org/licenses/LICENSE-2.0
#
#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS,
#  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#  See the License for the specific language governing permissions and
#  limitations under the License.
#  ============LICENSE_END=================================================

import json
import logging
from pathlib import Path
import time

from policy_manager import PolicyManager

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def load_config():
    config_path = Path(__file__).with_name("config.json")

    if not config_path.is_file():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")

    with config_path.open("r", encoding="utf-8") as config_file:
        config = json.load(config_file)

    if "PMS" not in config:
        raise KeyError(f"Missing PMS configuration in {config_path}")

    policy_body_path = Path(config["PMS"]["policy_body_path"])
    if not policy_body_path.is_absolute():
        policy_body_path = config_path.parent / policy_body_path
    if not policy_body_path.is_file():
        raise FileNotFoundError(f"Policy body file not found: {policy_body_path}")
    config["PMS"]["policy_body_path"] = str(policy_body_path)

    return config


def main():
    config = load_config()
    policy_manager = PolicyManager(config)

    rics = policy_manager.check_rics()
    if not rics:
        logger.error("No RICs returned by PMS; stopping.")
        return
    print(f"RICs: {rics}")

    policy_types = policy_manager.get_policy_types()
    print(f"Policy types: {policy_types}")

    try:
        while True:
            if not policy_manager.put_policy():
                logger.error("Failed to create or update the policy.")
            time.sleep(10)
    except KeyboardInterrupt:
        print("Keyboard interrupt received. Fetching policy instances...")
        policy_instances = policy_manager.get_policy_instances()
        print(f"Policy instances: {policy_instances}")


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, KeyError, json.JSONDecodeError) as error:
        logger.error("Unable to start PMS policy manager: %s", error)
