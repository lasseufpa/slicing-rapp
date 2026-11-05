#!/usr/bin/env bash

rapp_package=/home/k8s-admin/mariana/a1-policy-rapp/rapp-a1-policy.csar
manager_port=$(kubectl get svc rappmanager-exposed -n nonrtric \
    -o jsonpath='{.spec.ports[?(@.port==8080)].nodePort}')

if [ -z "$manager_port" ]; then
    echo "Erro: Não foi possível obter o nodePort do serviço rappmanager-exposed."
    exit 1
fi

curl -X POST "http://10.10.61.41:${manager_port}/rapps/rapp-a1-policy" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@${rapp_package}" -v

