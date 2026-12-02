FROM debian:bookworm-slim AS build

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates maven openjdk-17-jdk-headless g++ make libgmp-dev patch python3

WORKDIR /src

COPY --from=upstream source.tar.gz /tmp/alea.tar.gz
RUN echo '3b8a9c8e5c2fb2996b993326367fe81976be8ef130c346bf3e5c372a041e8f24  /tmp/alea.tar.gz' | sha256sum -c - && \
    tar -xzf /tmp/alea.tar.gz --strip-components=1 AleaBFT-543786ef199a/alea-java

WORKDIR /src/alea-java

RUN find bls \( -name '*.o' -o -name '*.d' -o -name '*.a' -o -name '*.so' \) -delete && \
    make -C bls/mcl -j4 lib/libmcl.a && \
    make -C bls/ffi/java JAVA_INC_DIR=/usr/lib/jvm/java-17-openjdk-amd64/include test

COPY confirmed.patch delivery.patch /tmp/

RUN patch -d /src -p1 < /tmp/confirmed.patch && patch -d /src -p1 < /tmp/delivery.patch
RUN --mount=type=cache,target=/root/.m2 mvn -B -ntp -Dmaven.test.skip=true clean package
RUN java -Djava.library.path=bls/lib -jar replica/target/replica-1.0-SNAPSHOT.jar -g 4

FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    openjdk-17-jre-headless libgmp10 python3 python3-grpcio python3-protobuf python3-grpc-tools python3-pkg-resources && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /alea
COPY --from=build /src/alea-java/replica/target/replica-1.0-SNAPSHOT.jar replica.jar
COPY --from=build /src/alea-java/client/target/client-1.0-SNAPSHOT.jar client.jar
COPY --from=build /src/alea-java/bls/lib/libblsjava.so /usr/lib/
COPY --from=build /tmp/bls.keys /tmp/bls.keys
COPY --from=build /src/alea-java/contract/src/main/proto /alea/proto

RUN mkdir -p /opt/alea-grpc && python3 -m grpc_tools.protoc -I/alea/proto \
    --python_out=/opt/alea-grpc --grpc_python_out=/opt/alea-grpc \
    /alea/proto/ClientService.proto /alea/proto/Setup6Service.proto
ENV LD_LIBRARY_PATH=/usr/lib PYTHONUNBUFFERED=1
COPY run.py /alea/run.py
