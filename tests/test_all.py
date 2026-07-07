import sys, os, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class TestModels(unittest.TestCase):
    def test_device_info(self):
        from app.models import DeviceInfo
        d = DeviceInfo(model_name="T", serial_number="S", firmware_version="F")
        self.assertEqual(d.vendor, "Unknown")
        self.assertEqual(d.capacity_gib(), 0.0)

    def test_smart_data(self):
        from app.models import SmartData, DeviceInfo, SmartAttribute
        sd = SmartData(device_info=DeviceInfo("T","S","F"))
        sd.attributes[5]=SmartAttribute(5,"R",100,100,10,0,"0",None)
        self.assertEqual(sd.get_attribute(5).name, "R")

class TestScore(unittest.TestCase):
    def test_calculate(self):
        from app.models import Evidence,EvidenceSeverity,SmartData,DeviceInfo
        from app.score import calculate_score
        sd=SmartData(DeviceInfo("T","S","F"))
        ev=[Evidence("T",EvidenceSeverity.CRITICAL,"t")]
        r=calculate_score(ev,sd)
        self.assertEqual(r.risk_level.value,"HIGH")

class TestParser(unittest.TestCase):
    def test_parse(self):
        from app.parser import SmartctlParser
        lines = [
            "Vendor Specific SMART Attributes with Thresholds:",
            "ID# ATTRIBUTE_NAME FLAG VALUE WORST THRESH TYPE UPDATED WHEN_FAILED RAW_VALUE",
            "  5 R 0x0033 100 100 010 Pre-fail Always - 0",
            "  9 P 0x0032 090 090 000 Old_age Always - 15234",
        ]
        d = SmartctlParser().parse("\n".join(lines))
        self.assertIn(5, d.attributes)
        self.assertEqual(d.attributes[9].raw, 15234)

if __name__=="__main__": unittest.main()