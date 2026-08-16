import os

import requests
from flask import Flask, jsonify
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor


def configure_tracing() -> None:
    provider = TracerProvider(
        resource=Resource.create({SERVICE_NAME: "service-a"})
    )
    exporter = OTLPSpanExporter(
        endpoint=os.getenv(
            "OTEL_EXPORTER_OTLP_ENDPOINT",
            "http://simplest-collector:4317",
        ),
        insecure=True,
    )
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)


configure_tracing()

app = Flask(__name__)
FlaskInstrumentor().instrument_app(app)
RequestsInstrumentor().instrument()
tracer = trace.get_tracer(__name__)


@app.get("/")
def create_order():
    with tracer.start_as_current_span("create_order"):
        response = requests.get(
            os.getenv("SERVICE_B_URL", "http://service-b:8080"),
            timeout=5,
        )
        response.raise_for_status()
        return jsonify(
            {
                "service": "service-a",
                "order": "created",
                "calculation": response.json(),
            }
        )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
