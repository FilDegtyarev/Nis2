import asyncio
import csv
import sys

import grpc
import ClientService_pb2 as client
import ClientService_pb2_grpc as client_rpc
import Setup6Service_pb2 as replica
import Setup6Service_pb2_grpc as replica_rpc


class Readiness(client_rpc.ConfirmationServiceServicer):
    def __init__(self):
        self.peers = set()
        self.ready = asyncio.Event()

    async def check(self, request, context):
        self.peers.add(context.peer())
        if len(self.peers) == 4:
            self.ready.set()
        return client.ClientAliveResponse()


async def run(input_path, sent_path):
    readiness = Readiness()
    server = grpc.aio.server()
    client_rpc.add_ConfirmationServiceServicer_to_server(readiness, server)
    server.add_insecure_port("127.0.0.1:32000")
    await server.start()
    channels = [grpc.aio.insecure_channel(f"127.0.0.1:{31000 + i}") for i in range(4)]
    stubs = [replica_rpc.StateMachineServiceStub(channel) for channel in channels]
    streams = {}
    try:
        await asyncio.gather(*(stub.check(replica.AliveRequest(), wait_for_ready=True, timeout=30)
                               for stub in stubs))
        await asyncio.wait_for(readiness.ready.wait(), timeout=30)
        with open(input_path, newline="") as source, open(sent_path, "w", newline="") as log:
            sent = csv.writer(log)
            sent.writerow(("tid", "replica"))
            for row in csv.DictReader(source):
                tid, target = int(row["tid"]), int(row["replica"])
                if target != tid % 4:
                    raise ValueError(f"tid {tid}: expected replica {tid % 4}, got {target}")
                if target not in streams:
                    streams[target] = stubs[target].replicate()
                await streams[target].write(replica.ReplicateRequest(
                    tid=tid, clientId=0, payload=tid.to_bytes(128, "big")))
                sent.writerow((tid, target))
                log.flush()
                await asyncio.sleep(0.1)
        for stream in streams.values():
            await stream.done_writing()
    finally:
        for channel in channels:
            await channel.close()
        await server.stop(0)


if __name__ == "__main__":
    asyncio.run(run(*sys.argv[1:]))
