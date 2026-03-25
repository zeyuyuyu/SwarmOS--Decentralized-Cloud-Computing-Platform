import asyncio
from dataclasses import dataclass
from typing import Dict, List, Optional
import json
import logging

@dataclass
class PeerResource:
    cpu_cores: int
    memory_mb: int 
    storage_gb: int
    bandwidth_mbps: int

@dataclass 
class Peer:
    id: str
    address: str
    port: int
    resources: PeerResource
    last_seen: float

class PeerManager:
    def __init__(self, host: str, port: int):
        self.host = host
        self.port = port
        self.peers: Dict[str, Peer] = {}
        self.resources = self._get_local_resources()
        self.logger = logging.getLogger('PeerManager')

    def _get_local_resources(self) -> PeerResource:
        # TODO: Implement actual resource detection
        return PeerResource(
            cpu_cores=4,
            memory_mb=8192,
            storage_gb=100,
            bandwidth_mbps=1000
        )

    async def start(self):
        self.server = await asyncio.start_server(
            self._handle_peer_connection, 
            self.host, 
            self.port
        )
        self.logger.info(f'Peer manager listening on {self.host}:{self.port}')
        await self._start_discovery()

    async def _handle_peer_connection(self, reader, writer):
        data = await reader.read(1024)
        msg = json.loads(data.decode())

        if msg['type'] == 'discovery':
            peer = Peer(
                id=msg['peer_id'],
                address=msg['address'],
                port=msg['port'], 
                resources=PeerResource(**msg['resources']),
                last_seen=asyncio.get_event_loop().time()
            )
            self.peers[peer.id] = peer
            
            # Send response with our info
            response = {
                'type': 'discovery_response',
                'peer_id': self.id,
                'resources': self.resources.__dict__
            }
            writer.write(json.dumps(response).encode())
            await writer.drain()

        writer.close()
        await writer.wait_closed()

    async def _start_discovery(self):
        while True:
            # Broadcast discovery message
            msg = {
                'type': 'discovery',
                'peer_id': self.id,
                'address': self.host,
                'port': self.port,
                'resources': self.resources.__dict__
            }

            # TODO: Implement actual network broadcast
            # For now just print discovery message
            self.logger.debug(f'Broadcasting discovery: {msg}')

            # Clean up stale peers
            now = asyncio.get_event_loop().time()
            stale_peers = [
                pid for pid, p in self.peers.items() 
                if now - p.last_seen > 60
            ]
            for pid in stale_peers:
                del self.peers[pid]

            await asyncio.sleep(30)

    def get_available_resources(self) -> List[PeerResource]:
        return [p.resources for p in self.peers.values()]

    async def request_resources(self, requirements: PeerResource) -> Optional[Peer]:
        # Find peer with matching resources
        for peer in self.peers.values():
            if (peer.resources.cpu_cores >= requirements.cpu_cores and
                peer.resources.memory_mb >= requirements.memory_mb and
                peer.resources.storage_gb >= requirements.storage_gb and
                peer.resources.bandwidth_mbps >= requirements.bandwidth_mbps):
                return peer
        return None