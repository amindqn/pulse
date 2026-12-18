import subprocess
import time

from server_case import ServerCase


class MonitorTests(ServerCase):
    def monitor(self, path='/ok'):
        return dict(name='API',url='http://fixture.test'+path,interval=10,timeout=1,expected=200)

    def test_validation(self):
        token = self.account('owner')
        for url in ['file:///tmp/x','http://localhost','http://127.0.0.1','http://169.254.169.254','http://[::1]','https://a.com@localhost','http://10.1.1.1','http://2130706433','http://fixture.test:8080','http://0x7f.0.0.1']:
            self.api('monitors',dict(self.monitor(),url=url),token,400)
        for key in ('timeout','interval','expected'):
            self.api('monitors',dict(self.monitor(),**{key:-1}),token,400)
        mid = self.api('monitors',self.monitor(),token,201)[0]['data']['id']
        self.api('monitors/pause',{'id':mid},self.account('other'),404)
        self.api('monitors/pause',{'id':mid},token)
        self.api('monitors',dict(self.monitor(),id=mid,name='Edited'),token)
        self.api('monitors/delete',{'id':mid},token)

    def wait_for(self, token, match):
        for _ in range(90):
            items = self.api('monitors',cookie=token)[0]['data']
            if match(items): return items
            time.sleep(.09)
        self.fail(str(items)[:500])

    def test_incident_and_recovery(self):
        token = self.account('incident')
        self.http.code = 503
        mid = self.api('monitors',self.monitor(),token,201)[0]['data']['id']
        failed = self.wait_for(token,lambda ms: ms[0]['status']=='offline')[0]
        self.assertEqual(failed['history'][0]['code'],503)
        self.assertIsNone(failed['incidents'][0]['end'])
        self.http.code = 200
        self.api('monitors/resume',{'id':mid},token)
        up = self.wait_for(token,lambda ms: ms[0]['status']=='online')[0]
        self.assertEqual(up['uptime'],50)
        self.assertIsNotNone(up['incidents'][0]['end'])
        self.api('monitors/delete',{'id':mid},token)

    def test_scheduler(self):
        token = self.account('jobs')
        self.http.peak = 0
        for n in range(6):
            self.api('monitors',self.monitor('/work'+str(n)),token,201)
        items = self.wait_for(token,lambda ms: all(m['status']=='online' for m in ms))
        self.assertTrue(2<=self.http.peak<=3,self.http.peak)
        self.assertTrue(all(len(m['history'])==1 for m in items))
        for item in items: self.api('monitors/delete',dict(id=item['id']),token)

    def test_timeout_redirect(self):
        token = self.account('timeout')
        for path in ['/slow','/redirect']:
            self.api('monitors',self.monitor(path),token,201)
        redirect,slow = self.wait_for(token,lambda ms: all(m['status']=='offline' for m in ms))
        self.assertEqual(redirect['history'][0]['code'],302)
        self.assertNotIn('/secret',self.http.paths)
        self.assertEqual(slow['history'][0]['code'],0)
        self.assertTrue(850<=slow['history'][0]['ms']<1900)

    def test_restart_and_retention(self):
        import sqlite3
        from contextlib import closing
        token = self.account('restart')
        mid = self.api('monitors',self.monitor('/restart'),token,201)[0]['data']['id']
        self.wait_for(token,lambda ms: ms[0]['status']=='online')
        self.stop()
        with closing(sqlite3.connect(self.env['DATABASE'])) as db:
            db.execute("UPDATE monitors SET busy=1,due=0 WHERE id=?",(mid,))
            db.executemany("INSERT INTO checks(monitor,ms,code,online) VALUES(?,10,?,?)",
                           [(mid,200 if n%2 else 500,n%2) for n in range(510)])
            db.commit()
            for table,limit in [('checks',500),('incidents',100)]:
                self.assertEqual(db.execute(f'SELECT count(*) FROM {table} WHERE monitor=?',(mid,)).fetchone()[0],limit)
        type(self).proc = subprocess.Popen(['./build/server'],env=self.env)
        for _ in range(70):
            if self.http.paths.count('/restart')>=2: break
            time.sleep(.05)
        self.assertEqual(self.http.paths.count('/restart'),2)
        self.api('monitors/delete',{'id':mid},token)
