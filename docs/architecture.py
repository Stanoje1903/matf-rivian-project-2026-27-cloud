from diagrams import Cluster, Diagram, Edge
from diagrams.aws.compute import Lambda
from diagrams.aws.database import Dynamodb
from diagrams.aws.integration import Eventbridge
from diagrams.aws.network import APIGateway
from diagrams.aws.storage import S3
from diagrams.onprem.client import Client, User
from diagrams.onprem.network import Internet

graph = {"pad": "0.4", "nodesep": "0.9", "ranksep": "1.6", "fontsize": "22", "splines": "spline"}
node = {"fontsize": "13"}
edge = {"fontsize": "13"}

with Diagram("Projekat · EV punjači u Srbiji", filename="/tmp/out/architecture",
             show=False, direction="LR", outformat="png",
             graph_attr=graph, node_attr=node, edge_attr=edge):
    browser = Client("Browser\nmapa punjača")
    you = User("Vi\nnpm run upload")
    ocm = Internet("Open Charge Map\napi.openchargemap.io")

    with Cluster("AWS (lokalno: MiniStack, localhost:4566)", graph_attr={"fontsize": "15"}):
        schedule = Eventbridge("EventBridge\nrate(5 minutes)")
        sync_fn = Lambda("syncChargers")
        table = Dynamodb("DynamoDB tabela\nchargers-local\nGSI TownIndex (town)")
        api = APIGateway("API Gateway\nHTTP API\nCORS: adresa stranice")
        get_fn = Lambda("getChargers")
        bucket = S3("S3 bucket\nev-chargers-web-local\nstatički sajt")

    schedule >> Edge(label="na svakih 5 min", color="#E7157B") >> sync_fn
    sync_fn >> Edge(label="GET /v3/poi?countrycode=RS", color="#232F3E") >> ocm
    sync_fn >> Edge(label="BatchWriteItem", style="dashed", color="#3334B9") >> table
    browser >> Edge(label="fetch GET /chargers?town=...", dir="both", color="#E7157B") >> api
    api >> Edge(label="GET /chargers", color="#E7157B") >> get_fn
    get_fn >> Edge(label="Query na TownIndex", style="dashed", color="#3334B9") >> table
    browser >> Edge(label="GET index.html, app.js", color="#7AA116") >> bucket
    you >> Edge(label="PutObject\nweb/*", color="#232F3E") >> bucket
