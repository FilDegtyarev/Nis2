import asyncio
import csv
import sys
import time
from pathlib import Path

import grpc
import ClientService_pb2 as client
import ClientService_pb2_grpc as client_rpc
import Setup6Service_pb2 as replica
import Setup6Service_pb2_grpc as replica_rpc


class Confirmations(client_rpc.ConfirmationServiceServicer):
    def __init__(self, events):
        self.events = events
        self.responders = {}
        self.pending = set()
        self.complete = asyncio.Event()
        self.peers = set()
        self.ready = asyncio.Event()

    def sending(self, tid, target):
        if tid in self.responders:
            raise ValueError(f"Duplicate input tid {tid}")
        self.responders[tid] = set()
        self.pending.add(tid)
        self.complete.clear()
        self.events.writerow(("send", tid, target, time.monotonic_ns()))

    async def confirm(self, requests, context):
        async for message in requests:
            stamp = time.monotonic_ns()
            if not message.HasField("replica") or message.replica not in range(4):
                await context.abort(grpc.StatusCode.INVALID_ARGUMENT, "Unknown replica")
            tid = message.tid
            self.events.writerow(("ack", tid, message.replica, stamp))
            if tid in self.pending:
                self.responders[tid].add(message.replica)
                if len(self.responders[tid]) == 2:
                    self.pending.remove(tid)
                    if not self.pending:
                        self.complete.set()
        return client.ConfirmResponse()

    async def check(self, request, context):
        self.peers.add(context.peer())
        if len(self.peers) == 4:
            self.ready.set()
        return client.ClientAliveResponse()


async def run(input_path, sent_path, events):
    readiness = Confirmations(events)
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
                request = replica.ReplicateRequest(tid=tid, clientId=0, payload=tid.to_bytes(128, "big"))
                readiness.sending(tid, target)
                await streams[target].write(request)
                sent.writerow((tid, target))
                log.flush()
                await asyncio.sleep(0.1)
        for stream in streams.values():
            await stream.done_writing()
        if readiness.pending:
            await asyncio.wait_for(readiness.complete.wait(), timeout=20)
    finally:
        for channel in channels:
            await channel.close()
        await server.stop(0)


if __name__ == "__main__":
    with Path(sys.argv[2]).with_name("client-events.csv").open("w", newline="", buffering=1) as log:
        events = csv.writer(log)
        events.writerow(("event", "tid", "replica", "monotonic_ns"))
        asyncio.run(run(*sys.argv[1:], events))
