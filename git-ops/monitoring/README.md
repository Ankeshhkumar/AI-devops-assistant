# Prometheus and Grafana

The backend exposes Prometheus metrics at `/metrics` through
`prometheus-fastapi-instrumentator`. Kubernetes resources in
`git-ops/ai-devops-gitops/` define the backend ServiceMonitor and alert rules.
The `kube-prometheus-stack-values.yaml` file configures the Prometheus and
Grafana chart for a small local kind cluster.

## Install the monitoring stack

Install the Prometheus Operator stack once in the cluster. Argo CD then manages
the app-specific ServiceMonitor and PrometheusRule alongside the backend.

```sh
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
kubectl create namespace monitoring --dry-run=client -o yaml | kubectl apply -f -
helm upgrade --install ai-monitoring prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --values git-ops/monitoring/kube-prometheus-stack-values.yaml
```

This chart installation is separate from the existing Argo CD Application, which
syncs `git-ops/ai-devops-gitops/` into the `default` namespace. Argo CD applies
the ServiceMonitor and alert rule; the Prometheus Operator discovers them because
the values file allows selectors across namespaces.

## Access Grafana

For local inspection, port-forward the Grafana service:

```sh
kubectl -n monitoring port-forward svc/ai-monitoring-grafana 3000:80
```

Open `http://localhost:3000`. The chart's generated admin password is stored in
the `ai-monitoring-grafana` Secret. Retrieve it locally and do not paste it into
logs or source control:

```sh
kubectl -n monitoring get secret ai-monitoring-grafana \
  -o jsonpath="{.data.admin-password}" | base64 -d
```

For a shared or production cluster, configure an ingress with TLS and managed
authentication instead of exposing Grafana publicly without protection.

## Validate the scrape

After Argo CD syncs the application manifests:

```sh
kubectl get servicemonitor,prometheusrule -n default
kubectl get pods -n default -l app=ai-backend
kubectl -n default port-forward svc/ai-backend-service 8000:8000
curl -fsS http://localhost:8000/metrics
```

In Prometheus, check **Status > Targets** for the `ai-backend` ServiceMonitor
target and confirm it is UP. Search for `http_requests_total` after generating
a few requests. Confirm the `AIBackendTargetDown` and
`AIBackendHighErrorRate` rules appear under **Alerts**.

Prometheus will only have samples from after scraping starts. Metrics and alert
rules may need time to become active. The high-error-rate alert requires enough
request traffic to evaluate meaningfully.
