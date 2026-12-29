"""Send a parent in traceparent to the instrumented worker's readiness handler."""
from urllib.request import Request, urlopen

from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.propagate import inject

provider = TracerProvider()
provider.add_span_processor(SimpleSpanProcessor(
    OTLPSpanExporter(timeout=2)))
with provider.get_tracer("lab-client").start_as_current_span("readiness.client") as parent:
    carrier = {}
    inject(carrier)
    with urlopen(Request("http://worker:8080/ready", headers=carrier), timeout=3) as response:
        print(response.status, carrier["traceparent"])
provider.shutdown()
