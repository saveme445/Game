"""CLAUSUS experimental reduced-order physical animation, SI units, 240 Hz.
No dependencies. Not an authoritative combat solver or full multibody dynamics.
Body yaw and sword yaw are two lumped inertias; pelvis translation is separate.
"""
from dataclasses import dataclass, asdict
import math

DT = 1 / 240
G = 9.81

def clamp(x, lo, hi):
    return max(lo, min(hi, x))

def smooth(t, keys):
    if t <= keys[0][0]: return keys[0][1]
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if t <= b:
            u=(t-a)/(b-a); return x+(y-x)*u*u*(3-2*u)
    return keys[-1][1]

@dataclass(frozen=True)
class Config:
    mass: float = 76.0
    torso_inertia: float = 3.8
    sword_mass: float = 1.4
    arm_inertia: float = 0.48
    sword_com_radius: float = 0.71
    sword_length: float = 1.05
    friction: float = 0.65
    ground_torque_limit: float = 85.0
    arm_torque_limit: float = 28.0
    target_mass: float = 12.0
    restitution: float = 0.15
    impact_radius: float = 0.96
    impact_angle: float = math.radians(18)
    @property
    def weapon_inertia(self):
        return self.arm_inertia+self.sword_mass*(self.sword_com_radius**2+self.sword_length**2/12)

@dataclass
class State:
    t: float=0.0
    x: float=0.0
    vx: float=0.0
    torso: float=0.0
    torso_w: float=0.0
    blade: float=math.radians(-9)
    blade_w: float=0.0
    target_x: float=0.0
    target_v: float=0.0
    hit: bool=False

# Artist-authored desired motion, not the output angles.
BODY=((0,0),(.5,-18),(.8,-20),(1.10,20),(1.38,27),(1.85,0),(2.3,0))
BLADE=((0,-9),(.5,-38),(.8,-45),(1.10,42),(1.38,53),(1.85,-9),(2.3,-9))
SHIFT=((0,0),(.5,-.09),(.8,-.10),(1.1,.10),(1.38,.10),(1.85,0),(2.3,0))

def tangential_impact(omega, target_v, inertia, radius, mass, restitution):
    """One-dimensional frictionless contact along tangential normal.
    Uses effective mass of rotational body and a translating target.
    Returns post velocities, impulse (N s), kinetic energy loss (J).
    """
    closing=radius*omega-target_v
    if closing<=0: return omega,target_v,0.,0.
    impulse=(1+restitution)*closing/(radius*radius/inertia+1/mass)
    w=omega-radius*impulse/inertia; v=target_v+impulse/mass
    loss=.5*inertia*(omega*omega-w*w)+.5*mass*(target_v*target_v-v*v)
    return w,v,impulse,loss

def step(s,c=Config(),dt=DT,contact=True):
    """Semi-implicit Euler with bounded actuators, one impact event.
    Target free-translates after contact; no target floor friction here.
    """
    if not 0<dt<=DT: raise ValueError('use fixed substeps <= 1/240 s')
    t=s.t+dt
    bt=math.radians(smooth(t,BODY)); wt=math.radians(smooth(t,BLADE)); xt=smooth(t,SHIFT)
    # Arm motor acts on relative angle, equal/opposite torso reaction.
    motor=clamp(95*((wt-bt)-(s.blade-s.torso))-12*(s.blade_w-s.torso_w),-c.arm_torque_limit,c.arm_torque_limit)
    ground=clamp(180*(bt-s.torso)-32*s.torso_w,-c.ground_torque_limit,c.ground_torque_limit)
    force=clamp(c.mass*(42*(xt-s.x)-13*s.vx),-c.friction*c.mass*G,c.friction*c.mass*G)
    tv=s.torso_w+dt*(ground-motor)/c.torso_inertia
    wv=s.blade_w+dt*motor/c.weapon_inertia
    torso=s.torso+dt*tv; blade=s.blade+dt*wv
    vx=s.vx+dt*force/c.mass; x=s.x+dt*vx
    impulse=loss=0.; hit=s.hit; target_v=s.target_v; target_x=s.target_x+dt*target_v
    # Continuous angular threshold TOI within the substep, exact for our
    # linear-in-angle substep path. Simplified tangent-plane contact geometry.
    if contact and not hit and s.blade<c.impact_angle<=blade and wv>0:
        f=(c.impact_angle-s.blade)/(blade-s.blade)
        wv,target_v,impulse,loss=tangential_impact(wv,target_v,c.weapon_inertia,c.impact_radius,c.target_mass,c.restitution)
        blade=c.impact_angle+(1-f)*dt*wv
        target_x+=(1-f)*dt*(target_v-s.target_v)
        hit=impulse>0
    n=State(t,x,vx,torso,tv,blade,wv,target_x,target_v,hit)
    d={'motor_torque_Nm':motor,'ground_torque_Nm':ground,'ground_force_N':force,'normal_force_N':c.mass*G,'impulse_Ns':impulse,'impact_energy_loss_J':loss,'contact_speed_mps':abs(wv)*c.impact_radius,'desired_blade_rad':wt,'desired_torso_rad':bt}
    return n,d

def simulate(c=Config(),seconds=2.5,contact=True):
    s=State(); result=[(s,{})]
    for _ in range(round(seconds/DT)):
        s,d=step(s,c,contact=contact);result.append((s,d))
    return result

def report(rows,c):
    data=[d for s,d in rows if d]; impacts=[(s,d) for s,d in rows if d.get('impulse_Ns',0)>0]
    return {'config':asdict(c),'dt_s':DT,'steps':len(rows)-1,'weapon_inertia_kgm2':c.weapon_inertia,'peak_contact_speed_mps':max(d['contact_speed_mps'] for d in data),'peak_motor_torque_Nm':max(abs(d['motor_torque_Nm']) for d in data),'peak_ground_force_N':max(abs(d['ground_force_N']) for d in data),'peak_ground_torque_Nm':max(abs(d['ground_torque_Nm']) for d in data),'max_friction_utilization':max(abs(d['ground_force_N'])/(c.friction*d['normal_force_N']) for d in data),'max_relative_yaw_deg':max(abs(math.degrees(s.blade-s.torso)) for s,d in rows),'impact_count':len(impacts),'impact':[{'time_s':s.t,'impulse_Ns':d['impulse_Ns'],'energy_loss_J':d['impact_energy_loss_J'],'target_velocity_mps':s.target_v} for s,d in impacts]}

if __name__=='__main__':
    import json
    for m in (1.4,3.0):
        c=Config(sword_mass=m); print(json.dumps(report(simulate(c),c),indent=2))
