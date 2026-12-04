"""Mobile API integration checks without audio hardware or a running Qt event loop."""
import io
import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from multipoint import LevelRecorder, read_csv_bytes, suggest_columns, MAX_SECONDS
from mobile_calibration import MobileCalibration
from Main import create_app
from test_player import TestPlayer
from test_multipoint import synthetic

class MobileCalibrationTests(unittest.TestCase):
    def setUp(self):
        self.main=SimpleNamespace(session_secret="test-only-secret", language="da",
            admin_pin="ADMINTEST",web_pin="VIEWERTEST",player_pin="PLAYERTEST",connected=True,test_player=TestPlayer(),
            current_device_index=1,current_device_name="Test input",stream_rate=48000,
            recorder=LevelRecorder(),bridge=SimpleNamespace(calibration_requested=Mock()))
        self.main.mobile_calibration=MobileCalibration(self.main)
        self.app=create_app(self.main)
        self.client=self.app.test_client()
        self.headers={"X-Requested-With":"AudioMeter"}
    def login(self,role):
        response=self.client.post("/api/login",json={"pin":self.main.admin_pin if role=="admin" else self.main.web_pin})
        self.assertEqual(response.status_code,200)
    def revision(self):
        return dict(self.headers, **{"X-Calibration-Revision":self.main.mobile_calibration.revision})
    def post(self,action,data=None):
        return self.client.post("/api/multipoint/"+action,json=data or {},headers=self.revision())
    def recording(self):
        self.login("admin")
        self.assertEqual(self.post("start").status_code,200)
        self.main.recorder.stop()
        pc,phone=synthetic()
        self.main.recorder.rows=pc
        csv="Timestamp;Sound level (dB)\n"+"".join(f"{t};{v}\n" for t,v in phone)
        return csv.encode()
    def upload(self,raw):
        return self.client.post("/api/multipoint/upload",data={"file":(io.BytesIO(raw),"phone.csv"),"replace":"yes"},headers=self.revision())
    def test_permissions(self):
        self.assertEqual(self.client.get("/api/multipoint/state").status_code,401)
        self.login("viewer")
        self.assertEqual(self.client.get("/calibration/multipoint").status_code,403)
        self.assertEqual(self.client.get("/api/multipoint/state").status_code,403)
        self.assertEqual(self.post("start").status_code,403)
        self.assertEqual(self.upload(b"Time,dB\n0,50").status_code,403)
    def test_page_in_both_languages(self):
        self.login("admin")
        for lang,title in (("da","Flerpunktkalibrering"),("en","Multipoint calibration")):
            page=self.client.get("/calibration/multipoint?lang="+lang)
            self.assertEqual(page.status_code,200)
            self.assertIn(title,page.get_data(as_text=True))
            self.assertIn("com.skypaw.decibel",page.get_data(as_text=True))
            self.assertIn("cz.lapnito.noiseledger",page.get_data(as_text=True))
    def test_full_workflow(self):
        raw=self.recording()
        self.assertEqual(self.client.get("/api/multipoint/state").json["maximum"],600)
        # Custom header required even for an authenticated admin.
        bad=self.client.post("/api/multipoint/upload",data={"file":(io.BytesIO(raw),"phone.csv")})
        self.assertEqual(bad.status_code,400)
        result=self.upload(raw)
        self.assertEqual(result.status_code,200,result.get_data(as_text=True))
        self.assertEqual(result.json["file_name"],"phone.csv")
        self.assertEqual(result.json["suggestion"]["level_col"],1)
        result=self.post("analyze",{"time_col":0,"level_col":1,"date_col":-1,"mode":"seconds","offset":None})
        self.assertEqual(result.status_code,200,result.get_data(as_text=True))
        self.assertTrue(result.json["acceptable"])
        token=result.json["token"]
        self.main.bridge.calibration_requested.emit.assert_not_called()
        self.assertEqual(self.post("apply",{"token":"wrong"}).status_code,400)
        self.assertEqual(self.post("apply",{"token":token}).status_code,200)
        self.main.bridge.calibration_requested.emit.assert_called_once()
        self.assertEqual(self.post("apply",{"token":token}).status_code,400)
    def test_new_upload_invalidates_result(self):
        raw=self.recording()
        self.assertEqual(self.upload(raw).status_code,200)
        fit=self.post("analyze",{"time_col":0,"level_col":1,"date_col":-1,"mode":"seconds","offset":None})
        self.assertEqual(fit.status_code,200)
        self.assertEqual(self.upload(raw).status_code,200)
        self.assertEqual(self.post("apply",{"token":fit.json["token"]}).status_code,400)
    def test_desktop_exclusion_and_device_change(self):
        self.login("admin")
        c=self.main.mobile_calibration
        self.assertTrue(c.begin_desktop())
        self.assertEqual(self.post("start").status_code,400)
        c.end_desktop()
        self.assertEqual(self.post("start").status_code,200)
        self.assertFalse(c.begin_desktop())
        self.main.current_device_index=2
        self.assertEqual(self.client.get("/api/multipoint/state").status_code,400)
        self.assertFalse(self.main.recorder.active)
    def test_cross_device_shared_session_and_conflict(self):
        raw=self.recording()
        other=self.app.test_client()
        self.assertEqual(other.post("/api/login",json={"pin":"ADMINTEST"}).status_code,200)
        stale=self.revision()
        uploaded=other.post("/api/multipoint/upload",data={"file":(io.BytesIO(raw),"phone.csv")},headers=stale)
        self.assertEqual(uploaded.status_code,200)
        self.assertEqual(self.client.get("/api/multipoint/state").json["file_name"],"phone.csv")
        self.assertEqual(self.client.post("/api/multipoint/start",json={"replace":True},headers=stale).status_code,409)
        self.assertEqual(self.post("start").status_code,409)
        fit=self.post("analyze",{"time_col":0,"level_col":1,"date_col":-1,"mode":"seconds","offset":None})
        self.assertEqual(fit.status_code,200)
        shared=other.get("/api/multipoint/state").json
        self.assertEqual(shared["result"]["token"],fit.json["token"])
        self.assertEqual(other.post("/api/multipoint/apply",json={"token":fit.json["token"]},headers=self.revision()).status_code,200)
        self.assertTrue(self.client.get("/api/multipoint/state").json["applied"])

    def test_player_permissions(self):
        self.assertEqual(self.client.post("/api/login",json={"pin":"PLAYERTEST"}).json["role"],"player")
        self.assertEqual(self.client.get("/player").status_code,200)
        self.assertEqual(self.client.get("/player/control").status_code,403)
        self.assertEqual(self.client.get("/api/multipoint/state").status_code,403)
        self.assertEqual(self.client.post("/api/player/arm",json={"tab":"abcdefgh"},headers=self.headers).status_code,200)
        self.assertEqual(self.client.post("/api/player/command",json={"action":"manual","value":30},headers=self.headers).status_code,403)

    def test_csv_preamble(self):
        headers,rows=read_csv_bytes(b"Report title\nDevice,Phone\nTime;SPL (dB);Max\n"+"".join(f"{i};60,2;70\n" for i in range(40)).encode())
        self.assertEqual(headers,["Time","SPL (dB)","Max"])
        self.assertEqual(suggest_columns(headers,rows)["level_col"],1)
    def test_limit(self):
        self.assertEqual(MAX_SECONDS,600)
        self.recording()
        result=self.upload(b"a"*12_100_000)
        self.assertEqual(result.status_code,413)

if __name__=="__main__":
    unittest.main()
