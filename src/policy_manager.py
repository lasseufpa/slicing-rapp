import json
import logging
import random
import requests

logger = logging.getLogger(__name__)

class PolicyManager(object):
    def __init__(self, config):
        self.config = config
        self.base_url_pms = config['PMS']['base_url_pms']
        self.policy_type_to_use = config['PMS']['policy_type_to_use']
        self.ric_to_use = config['PMS']['ric_to_use']
        self.policy_body_path = config['PMS']['policy_body_path']
        self.policy_id_to_use = config['PMS']['policy_id_to_use']

    def put_policy(self):
        """Sends a PUT request to the PMS to create or update a policy instance using the policy body defined in the policy_body.json file. The threshold value is randomly generated and replaces the placeholder 'XXX' in the policy body."""
        
        url = self.base_url_pms + "/policies"

        with open(self.policy_body_path, 'r', encoding='utf-8') as f:
            policy_data = f.read()

        headers = {"content-type": "application/json"}

        threshold = random.randint(10 ** (15 - 1), (10**15) - 1)
        policy_obj = json.loads(policy_data.replace("XXX", str(threshold)))

        body = {
            "ric_id": self.ric_to_use,
            "policy_id": self.policy_id_to_use,
            "policy_data": policy_obj,
            "policytype_id": self.policy_type_to_use,
        }

        logger.info(f"PUT {url} with body: {body}")

        response = requests.put(url, json=body, headers=headers, verify=False)

        if not response.ok:
            logger.error(f"Error in connection to PMS for policy creation: {response.status_code}")
            logger.error(response.text)
            return False
        else:
            logger.info(f"Updated policy {self.policy_id_to_use} threshold now: {threshold}")
            return True

    def check_rics(self):
        url = self.base_url_pms + "/rics"
        response = requests.get(url, verify=False)
        if not response.ok:
            logger.error(f"Unable to get RICs from PMS: {response.status_code}")
            logger.error(response.text)
            return {}
        return response.json()

    def get_policy_instances(self):
        url = self.base_url_pms + "/policies/" + self.policy_id_to_use
        response = requests.get(url, verify=False)
        if not response.ok:
            logger.error(f"Unable to get policy instances of policy type {self.policy_id_to_use}: {response.status_code}")
            logger.error(response.text)
            return False
        return response.json()

    def get_policy_types(self):
        url = self.base_url_pms + "/policy-types"
        response = requests.get(url, verify=False)
        if not response.ok:
            logger.error(f"Unable to get policy types from PMS: {response.status_code}")
            logger.error(response.text)
            return False
        return response.json()
