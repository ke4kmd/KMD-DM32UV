from bridge import yaml_text,check
from panel import presets
from tracker import parse,positions
from datetime import datetime, timezone
from KMD_CPS import KMD
import tkinter as tk
import unittest
class Tests(unittest.TestCase):
    def test_profiles(self):
        rows=presets('CB')+presets('220')
        self.assertEqual(len({r['RX Frequency'] for r in rows}),41)
        self.assertEqual(rows[18]['RX Frequency'],'27.185')
        self.assertEqual(rows[22]['RX Frequency'],'27.255')
        self.assertEqual(yaml_text(rows,{}).count('rxOnly: true'),41)
        for mode,field,bad in [('NXDN','RAN','64'),('P25','NAC','ABC0')]:
            with self.assertRaises(ValueError):check({**rows[-1],'Mode':mode,field:bad})
    def test_window(self):
        root=tk.Tk()
        try:
            app=KMD(root)
            root.update()
            self.assertEqual(app.aprs_values()['ctcss_hz'],'100.0')
            app.add_band('CB');app.add_band('CB');root.update()
            self.assertEqual(len(app.tree.get_children()),40)
            app.apply_colors({'DMR':'#ffeecc'})
            self.assertEqual(app.payload()['display']['row_colors']['DMR'],'#ffeecc')
            for label in ('APRS','Sky view'):
                app.nav.selection_set(label);root.update()
                self.assertTrue(app.fullscreen)
                app.full(False);root.update()
        finally:root.destroy()
    def test_orbit(self):
        with self.assertRaises(ValueError):parse('not a satellite file')
        with self.assertRaises(ValueError):positions([],91,0,datetime.now(timezone.utc))
if __name__=='__main__':unittest.main()
