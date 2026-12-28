import unittest
from unittest.mock import patch, Mock
from types import SimpleNamespace as Obj
import os, psutil
import mac_peer

class Peer(unittest.TestCase):
    def setUp(self):
        self.request=Obj(client=Obj(host='127.0.0.1',port=55555),scope={'server':('127.0.0.1',8769)})
        p=self.process=Mock(info={'name':'Adobe Photoshop 2026'},pid=123)
        p.uids.return_value=Obj(effective=os.geteuid())
        p.is_running.return_value=True
        self.connection=Obj(status=psutil.CONN_ESTABLISHED,laddr=('127.0.0.1',55555),raddr=('127.0.0.1',8769))
        p.net_connections.return_value=[self.connection]
    def test_signature_and_ownership(self):
        with patch.object(psutil,'process_iter',return_value=[self.process]),patch.object(mac_peer.subprocess,'run') as verify:
            verify.return_value.returncode=1
            self.assertFalse(mac_peer.trusted(self.request))
            verify.return_value.returncode=0
            self.assertTrue(mac_peer.trusted(self.request))
            self.process.net_connections.side_effect=[[self.connection],[]]
            self.assertFalse(mac_peer.trusted(self.request))
            self.process.net_connections.side_effect=psutil.AccessDenied(123)
            self.assertFalse(mac_peer.trusted(self.request))
    def test_other_address(self):
        self.request.client.host='192.168.1.23'
        self.assertFalse(mac_peer.trusted(self.request))
if __name__=='__main__':unittest.main()
