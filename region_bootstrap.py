"""Seeded, aggregate prehistory prototype; independent of the local MapWorld clock."""
import argparse
import json
import random
from weather_model import weather_probabilities
from pathlib import Path

# Areas refer to macro regions, not a literal tile allocation.
AREAS={"WEST":360000,"EAST":90000,"CENTRUM":540000,"DIVIDE":210000}
# id, label, kind, representative residents, established cultivated lots
WEST=(
("w_cap","王都核心","capital",80,0),("w_noble","王領莊園","estate",48,55),
("w_res","平民住宅區","residential",70,0),("w_mix","工坊住商區","mixed",65,0),
("w_market","河港商業區","commerce",70,0),("w_school","王立學區","education",55,0),
("w_church","教廷區","church",40,0),("w_grain","西部穀倉","agriculture",110,240),
("w_serf","農奴屯墾區","agriculture",100,200),("w_herd","高地牧區","pastoral",70,130),
("w_mine","北部礦區","mining",70,0),("w_fish","南部漁區","fishery",65,0),
("w_forest","林業與木材區","forestry",60,0),("w_navy","聖戰士軍港","naval",65,0))
EAST=(
("e_cap","總理府與議會區","capital",75,0),("e_res","家族與平民住宅區","residential",70,0),
("e_mix","商港與住商區","mixed",80,0),("e_school","聯合大學學區","education",75,0),
("e_relic","本土遺跡與修復工坊","archaeology",55,0),("e_navy","禁衛軍聯合軍港","naval",65,0))
CENTRUM=(
("c_north","北部屯墾區","agriculture",110,250),("c_south","南部灌溉農區","agriculture",110,250),
("c_grain","中央穀倉區","agriculture",120,260),("c_serf","領地農奴聚落","agriculture",90,180),
("c_herd","平原牧區","pastoral",70,130),("c_market","內陸商港","commerce",80,0),
("c_town","復興住商城鎮","mixed",75,0),("c_estate","地方軍閥莊園","estate",60,100),
("c_school","考古與魔法學區","education",65,0),("c_ruin","古代遺跡群","archaeology",45,0),
("c_dungeon","地下城勘查區","dungeon",35,0))
DIVIDE=(
("d_north","北部尖峰群","mountain",0,0),("d_waters","中央內海水道","waterway",0,0),
("d_gorges","南部峽谷群","mountain",0,0),("d_cross","中立性航道概念區","waterway",0,0))
SEASONS=("spring","summer","autumn","winter")
# These are game-balancing multipliers, not meteorology. Events are shared per district/season.
WEATHER=(("normal",1.0,50),("good_rain",1.2,18),("bumper",1.5,9),
         ("storm",.65,10),("hail",.45,5),("drought",.55,5),("frost",.35,3))
SEASON_FACTOR=(.85,1.15,1.3,.25)
DEMAND=144  # representative portions/person/90-day season
BASE_YIELD=240
INITIAL_TAX=.15


def bootstrap(seed=42, years=4, luck_by_region=None):
    if type(years) is not int or not 4<=years<=20:
        raise ValueError("Prehistory must cover 4..20 full years")
    rng=random.Random(seed)
    luck_by_region={} if luck_by_region is None else luck_by_region
    regions={}
    for geo,rows in (("WEST",WEST),("EAST",EAST),("CENTRUM",CENTRUM),("DIVIDE",DIVIDE)):
        for rid,name,kind,pop,lots in rows:
            state="EAST" if geo=="CENTRUM" else geo if geo in ("WEST","EAST") else None
            regions[rid]={"name":name,"geography":geo,"controller":state,"kind":kind,
                          "population":pop,"cultivated_lots":lots,"food":2*DEMAND*pop}
    treasury={"WEST":0,"EAST":0}
    tax={s:INITIAL_TAX for s in treasury}
    history=[]
    for step in range(years*4):
        season=step%4
        before=sum(r["food"] for r in regions.values())+sum(treasury.values())
        gross=taxed=consumed=relief=redistributed=shortage=0
        events={}
        for rid,r in regions.items():
            if not r["cultivated_lots"]: continue
            weather,factor,_=rng.choices(WEATHER,weights=weather_probabilities(WEATHER,luck_by_region.get(rid,())),k=1)[0]
            harvest=round(r["cultivated_lots"]*BASE_YIELD*SEASON_FACTOR[season]*factor)
            levy=int(harvest*tax[r["controller"]])
            r["food"]+=harvest-levy
            treasury[r["controller"]]+=levy
            gross+=harvest; taxed+=levy
            events[rid]={"weather":weather,"gross":harvest,"tax":levy}
        # Abstract regional redistribution, no claims of market prices or route simulation.
        shortages={}
        policies={}
        for state in treasury:
            group=[r for r in regions.values() if r["controller"]==state]
            need=sum(r["population"]*DEMAND for r in group)
            # Transfer surplus above next season's reserve to districts needing current food.
            for dest in group:
                gap=max(0,dest["population"]*DEMAND-dest["food"])
                for src in group:
                    if src is dest or not gap: continue
                    amount=min(gap,max(0,src["food"]-2*src["population"]*DEMAND))
                    src["food"]-=amount; dest["food"]+=amount; gap-=amount
                    redistributed+=amount
                grant=min(gap,treasury[state])
                treasury[state]-=grant; dest["food"]+=grant; relief+=grant
            deficit=0
            for r in group:
                required=r["population"]*DEMAND
                eaten=min(required,r["food"])
                r["food"]-=eaten; consumed+=eaten; deficit+=required-eaten
            shortage+=deficit; shortages[state]=deficit
            # Explicit synthetic policy, not a king/prime minister LLM decision.
            old=tax[state]
            if deficit: tax[state]=max(.05,round(old-.02,2))
            elif treasury[state]<need//5: tax[state]=min(.30,round(old+.01,2))
            elif treasury[state]>need*2: tax[state]=max(.05,round(old-.01,2))
            policies[state]={"previous_tax":old,"next_tax":tax[state],"unmet_food":deficit}
        after=sum(r["food"] for r in regions.values())+sum(treasury.values())
        if before+gross-consumed!=after: raise AssertionError("Food conservation")
        history.append({"year":step//4-years,"season":SEASONS[season],"gross":gross,
                        "tax":taxed,"relief":relief,"redistributed":redistributed,
                        "consumed":consumed,"unmet_food":shortage,"stock_before":before,
                        "stock_after":after,"weather":events,"policies":policies})
    # Birth snapshot: already established fields, independent growth phases.
    for r in regions.values():
        n=r["cultivated_lots"]
        ready=n//5
        r["crop_snapshot"]={"cleared":n,"growing":n-ready,"ready":ready,
                            "remaining_growth_fraction":round(rng.uniform(.15,.85),3) if n-ready else None}
    return {"version":1,"seed":seed,"prehistory_years":years,"areas_km2":AREAS.copy(),
            "regions":regions,"treasury_food":treasury,"tax_rates":tax,"history":history,
            "birth_season":"spring","birth_year":0,
            "scope":"aggregate prototype; not character-level or playable MapWorld"}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--years",type=int,default=4)
    p.add_argument("--output",default="regional_snapshot.json")
    a=p.parse_args()
    w=bootstrap(a.seed,a.years)
    Path(a.output).write_text(json.dumps(w,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"regions":len(w["regions"]),"seasons":len(w["history"]),
          "cultivated_lots":sum(r["cultivated_lots"] for r in w["regions"].values()),
          "remaining_food":sum(r["food"] for r in w["regions"].values())+sum(w["treasury_food"].values()),
          "total_unmet_food":sum(h["unmet_food"] for h in w["history"]),
          "output":a.output},ensure_ascii=False))
