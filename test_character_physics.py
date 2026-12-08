import math,unittest
from character_physics import *

class PhysicsTests(unittest.TestCase):
    def test_impulse(self):
        w,v,I,r,m,e=5.,0.,1.3,.96,12.,.15
        nw,nv,J,loss=tangential_impact(w,v,I,r,m,e)
        self.assertAlmostEqual(I*w+m*r*v,I*nw+m*r*nv,places=12)
        self.assertAlmostEqual(nv-r*nw,e*(r*w-v),places=12)
        self.assertGreater(loss,0)
    def test_separating_contact(self):
        self.assertEqual(tangential_impact(-1,0,1,.96,12,.15),(-1,0,0.,0.))
    def test_limits_and_single_hit(self):
        for mass in (1.4,3.):
            c=Config(sword_mass=mass); r=report(simulate(c),c)
            self.assertEqual(r['impact_count'],1)
            self.assertLessEqual(r['peak_motor_torque_Nm'],c.arm_torque_limit)
            self.assertLessEqual(r['peak_ground_torque_Nm'],c.ground_torque_limit)
            self.assertLessEqual(r['max_friction_utilization'],1)
    def test_mass_changes_motion(self):
        a,b=[report(simulate(c),c) for c in (Config(),Config(sword_mass=3.))]
        self.assertGreater(b['impact'][0]['time_s'],a['impact'][0]['time_s'])
        self.assertGreater(b['weapon_inertia_kgm2'],a['weapon_inertia_kgm2'])
    def test_no_contact(self):
        c=Config(); self.assertEqual(report(simulate(c,contact=False),c)['impact_count'],0)
    def test_timestep_refinement(self):
        c=Config(); s=State(); impact=[]
        for i in range(1200):
            s,d=step(s,c,dt=DT/2)
            if d['impulse_Ns']>0:impact.append((s.t,d['impulse_Ns']))
        coarse=report(simulate(c),c)['impact'][0]
        self.assertEqual(len(impact),1)
        self.assertLess(abs(impact[0][0]-coarse['time_s']),.015)
        self.assertLess(abs(impact[0][1]-coarse['impulse_Ns'])/coarse['impulse_Ns'],.05)
if __name__=='__main__':unittest.main()
