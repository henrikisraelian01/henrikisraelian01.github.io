import React, { useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  CheckCircle2,
  Database,
  Download,
  FileText,
  FlaskConical,
  Lock,
  Printer,
  RefreshCw,
  ShieldCheck,
  Sliders,
  Users,
  XCircle,
} from "lucide-react";
import { PROFILE_AUDIT } from "./profileAudit";

// ============================================================================
// MLB PLAYER DEVELOPMENT PLATFORM — VERSION 3.5 (PORTFOLIO SIGNATURE EDITION)
// 2026 portfolio snapshot | N=60 Conversion
// LOOCV Ridge Benchmark | Hard Quarantine Export Gate | 54 Regression Tests
// ============================================================================

export type RoleType = "PITCHER" | "HITTER";
export type EpistemicTag =
  | "OBSERVED_2026"
  | "SOURCE_GROUNDED_IDENTITY"
  | "LITERATURE_CALIBRATED_PRIOR"
  | "COHORT_EMPIRICAL_FIT"
  | "EXPERIMENTAL_COACHING_PRIOR";

export interface RegistryRecord {
  mlbamId: number;
  fangraphsId: number;
  name: string;
  team: string;
  season: number;
  role: RoleType;
  pitches: number;
  paOrTbf: number;
  compBbe: number;
  buntBbe: number;
  avgEvComp: number;
  kPct: number;
  bbPct: number;
  barrelPct: number;
  hardHitPct: number;
  batSpeed: number | null;
  swingLength: number | null;
  sprintSpeed: number | null;
  canonicalFip: number | null;
  wrcPlus: number | null;
}

export const EXPECTED_REGISTRY_FNV1A32 = "e1e1f893";
export const EXPECTED_REGISTRY_SHA256 = "b9c35a7474e89da18cb9b5851c0a833945fa9135cf1492274f780676f0e917c1";

export const SAVANT_REFERENCE_REGISTRY: Readonly<Record<string, Readonly<RegistryRecord>>> = Object.freeze({
  scott: Object.freeze({
    mlbamId: 681035,
    fangraphsId: 30107,
    name: "Christian Scott",
    team: "NYM",
    season: 2026,
    role: "PITCHER",
    pitches: 1964,
    paOrTbf: 474,
    compBbe: 284,
    buntBbe: 7,
    avgEvComp: 86.8,
    kPct: 28.3,
    bbPct: 9.9,
    barrelPct: 6.3,
    hardHitPct: 34.5,
    batSpeed: null,
    swingLength: null,
    sprintSpeed: null,
    canonicalFip: 3.61,
    wrcPlus: null,
  }),
  slaten: Object.freeze({
    mlbamId: 686580,
    fangraphsId: 25648,
    name: "Justin Slaten",
    team: "BOS",
    season: 2026,
    role: "PITCHER",
    pitches: 508,
    paOrTbf: 137,
    compBbe: 90,
    buntBbe: 1,
    avgEvComp: 88.3,
    kPct: 28.5,
    bbPct: 5.8,
    barrelPct: 4.4,
    hardHitPct: 36.7,
    batSpeed: null,
    swingLength: null,
    sprintSpeed: null,
    canonicalFip: 3.04,
    wrcPlus: null,
  }),
  delauter: Object.freeze({
    mlbamId: 800050,
    fangraphsId: 32127,
    name: "Chase DeLauter",
    team: "CLE",
    season: 2026,
    role: "HITTER",
    pitches: 2144,
    paOrTbf: 559,
    compBbe: 413,
    buntBbe: 0,
    avgEvComp: 91.4,
    kPct: 14.7,
    bbPct: 10.7,
    barrelPct: 6.3,
    hardHitPct: 46.3,
    batSpeed: 71.5,
    swingLength: 7.2,
    sprintSpeed: 26.8,
    canonicalFip: null,
    wrcPlus: 131,
  }),
  bazzana: Object.freeze({
    mlbamId: 683953,
    fangraphsId: 34967,
    name: "Travis Bazzana",
    team: "CLE",
    season: 2026,
    role: "HITTER",
    pitches: 2085,
    paOrTbf: 517,
    compBbe: 342,
    buntBbe: 5,
    avgEvComp: 87.6,
    kPct: 20.7,
    bbPct: 10.8,
    barrelPct: 5.2,
    hardHitPct: 36.2,
    batSpeed: 69.8,
    swingLength: 7.3,
    sprintSpeed: 28.3,
    canonicalFip: null,
    wrcPlus: 110,
  }),
});

export function fnv1a32Hex(payload: string): string {
  let h = 0x811c9dc5;
  for (let i = 0; i < payload.length; i++) {
    h ^= payload.charCodeAt(i) & 0xff;
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  return h.toString(16).padStart(8, "0");
}

export function buildCanonicalRegistryAnchor(
  reg: Readonly<Record<string, Readonly<RegistryRecord>>>,
  tamperSig = false
): string {
  const keys = ["scott", "slaten", "delauter", "bazzana"];
  const base = keys
    .map((k) => {
      const r = reg[k];
      return `${k}:${r.mlbamId}:${r.pitches}:${r.paOrTbf}:${r.kPct.toFixed(1)}:${r.bbPct.toFixed(1)}:${r.compBbe}:${r.avgEvComp.toFixed(1)}`;
    })
    .join("|");
  return tamperSig ? `${base}|TAMPERED` : base;
}

// Stabilization constants k (Russell Carleton / FanGraphs literature priors)
export const STABILIZATION_K = Object.freeze({
  kPct: { k: 70, unit: "TBF/PA", source: "Carleton / FanGraphs PA stabilization" },
  bbPct: { k: 170, unit: "TBF/PA", source: "Carleton / FanGraphs walk-rate stabilization" },
  hrPerBfPct: { k: 300, unit: "TBF/PA", source: "HR/BF stabilization denominator" },
  avgEv: { k: 60, unit: "Comp BBE", source: "Statcast competitive BBE stabilization" },
  barrelPct: { k: 50, unit: "Comp BBE", source: "Statcast barrel-rate stabilization" },
  extensionIvb: { k: 20, unit: "Pitches", source: "Hawk-Eye release/kinematic stabilization" },
  chasePct: { k: 150, unit: "Out-Zone Pitches", source: "Swing-Take discipline stabilization" },
  oaa: { k: 250, unit: "Fielding Opps", source: "Statcast defensive OAA multi-month constant" },
  sprintSpeed: { k: 15, unit: "Comp Runs", source: "Statcast 90-ft sprint stabilization" },
});

// ============================================================================
// EMBEDDED 60-PITCHER DOCUMENTED MLB STARTER-TO-RELIEVER CONVERSION CSV
// ============================================================================
export const EMBEDDED_COHORT_60_CSV = `pitcher_id,name,team_transition,seasons,transition_type,starter_pitches_app,reliever_pitches_app,starter_tbf,reliever_tbf,starter_velo,reliever_velo,starter_k_pct,starter_bb_pct,starter_hbp_pct,starter_hr_bf_pct,starter_bf_ip,reliever_k_pct,reliever_bb_pct,reliever_hbp_pct,reliever_hr_bf_pct,reliever_bf_ip,c_fip,starter_fip_canonical,reliever_fip_canonical,observed_delta_fip
whitlock_21,Garrett Whitlock,NYY-MiLB->BOS,2019-2021,Upper-MiLB SP to MLB Multi-IP RP,84.0,25.4,318,294,93.6,95.5,22.6,6.9,0.9,2.2,4.22,27.6,5.8,1.0,2.04,4.01,3.17,3.457,2.838,-0.619
slaten_24,Justin Slaten,TEX-AA/AAA->BOS,2022-2024,MiLB SP to Rule 5 MLB RP,76.0,20.6,285,221,94.4,96.2,24.2,8.8,1.1,2.81,4.3,26.2,4.1,0.5,1.81,4.0,3.125,3.892,2.522,-1.37
king_22,Michael King,NYY,2020-2022,MLB Swing SP to Setup RP,68.5,23.8,272,201,93.8,95.7,22.8,8.5,1.1,3.31,4.31,32.8,7.9,1.0,1.49,3.94,3.112,4.243,2.343,-1.9
mchugh_21,Collin McHugh,HOU->TB,2019-2021,MLB SP to Multi-IP Opener/RP,74.0,26.2,314,252,91.1,93.0,26.1,9.6,1.3,4.14,4.21,29.4,4.8,0.8,1.19,3.94,3.17,4.615,2.125,-2.49
hendriks_19,Liam Hendriks,OAK,2015-2019,Rotation/Long to Closer,62.0,18.2,280,337,94.3,96.8,23.9,7.1,0.7,2.86,4.25,36.8,6.2,0.6,1.48,3.96,3.214,3.757,1.869,-1.888
davis_14,Wade Davis,KC,2013-2014,MLB SP to Setup RP,91.2,15.8,610,274,93.2,96.1,18.7,9.0,0.8,3.11,4.5,39.8,8.4,0.4,0.0,3.81,3.132,4.591,1.105,-3.486
miller_12,Andrew Miller,BOS,2011-2012,MLB SP to Leverage LHRP,86.4,16.9,305,169,93.1,95.8,16.7,13.8,1.3,3.28,4.67,30.2,11.8,1.2,1.18,4.2,3.095,5.642,2.84,-2.802
britton_14,Zack Britton,BAL,2013-2014,MLB SP to Closer,88.5,15.2,186,293,92.8,95.9,14.5,9.1,1.1,2.69,4.65,21.2,7.8,0.7,1.37,3.84,3.132,4.833,3.167,-1.666
diaz_16,Edwin Diaz,SEA-AA->SEA,2015-2016,AA SP to MLB High-K RP,86.0,17.4,412,217,94.6,97.6,26.2,8.3,1.0,2.67,4.24,40.6,6.9,0.9,2.3,4.19,3.147,3.58,1.978,-1.602
iglesias_17,Raisel Iglesias,CIN,2015-2017,MLB Rookie SP to Closer,89.0,17.9,397,304,93.4,96.0,26.2,7.1,1.3,2.77,4.16,30.3,8.9,0.7,1.64,4.0,3.158,3.524,2.739,-0.785
holmes_22,Clay Holmes,PIT->NYY,2018-2022,MLB/AAA SP to Groundball Closer,72.0,15.6,127,260,93.7,96.6,16.5,18.1,2.4,1.57,4.82,25.0,7.7,1.5,0.77,4.08,3.112,5.469,2.606,-2.863
lopez_23,Reynaldo Lopez,CHW,2020-2022,MLB SP to Setup RP,84.5,16.1,520,261,94.8,97.5,20.6,9.2,1.2,3.85,4.38,24.1,4.2,0.8,0.38,3.99,3.112,4.866,1.984,-2.882
jax_22,Griffin Jax,MIN,2021-2022,MLB Rookie SP to Setup RP,79.4,16.4,360,294,93.1,95.6,18.1,8.1,1.1,6.39,4.39,26.5,6.8,0.7,2.38,4.06,3.112,6.381,3.13,-3.251
hoffman_23,Jeff Hoffman,COL/CIN->PHI,2021-2023,MLB SP to High-Leverage RP,77.2,16.8,333,209,94.0,96.5,23.7,13.5,1.5,3.6,4.56,33.0,9.1,1.0,1.44,3.99,3.255,5.28,2.577,-2.703
abreu_22,Bryan Abreu,HOU-MiLB->HOU,2019-2022,AA/AAA SP to MLB Setup RP,82.0,17.5,375,251,94.5,97.1,29.6,12.8,1.6,2.4,4.35,35.1,10.4,1.2,0.8,4.16,3.112,3.773,2.072,-1.701
gaddis_24,Hunter Gaddis,CLE,2023-2024,MLB Spot SP to Setup RP,78.6,14.9,185,290,92.8,95.7,13.0,7.6,1.1,4.86,4.4,22.8,4.5,0.7,1.38,3.88,3.125,5.909,2.657,-3.252
csmith_24,Cade Smith,CLE-MiLB->CLE,2022-2024,MiLB Multi-IP/SP to Setup RP,54.0,16.4,240,293,94.6,96.7,30.8,10.4,1.2,2.5,4.24,35.2,5.8,0.7,0.34,3.89,3.125,3.367,1.317,-2.05
mmiller_24,Mason Miller,OAK,2023-2024,MLB Rookie SP to Closer,77.5,16.9,142,251,98.8,100.9,26.8,11.3,1.4,1.41,4.26,41.8,8.4,0.8,2.39,3.86,3.125,3.246,2.163,-1.083
graveman_21,Kendall Graveman,SEA,2018-2021,MLB SP to Sinker Closer,88.0,15.3,390,218,93.4,96.4,16.9,7.9,1.3,3.59,4.46,28.0,9.2,1.4,1.38,3.89,3.17,4.975,2.926,-2.049
pomeranz_19,Drew Pomeranz,SF->MIL,2019-2019,Mid-Season SP to Leverage RP,83.2,16.5,355,114,91.7,95.3,23.4,10.7,1.1,4.79,4.55,42.1,7.0,0.9,2.63,3.93,3.214,5.529,2.18,-3.349
bradley_17,Archie Bradley,ARI,2016-2017,MLB SP to Setup RP,94.0,17.8,628,289,93.3,95.9,22.8,10.7,0.8,2.55,4.43,27.3,7.3,0.7,1.38,3.96,3.158,4.135,2.657,-1.478
pressly_19,Ryan Pressly,MIN-MiLB->HOU,2013-2019,MiLB SP to Elite Setup/Closer,84.0,15.1,340,211,93.6,95.8,20.6,7.9,0.9,2.35,4.28,34.1,5.7,0.5,2.84,3.88,3.214,3.888,2.722,-1.166
sewald_21,Paul Sewald,NYM->SEA,2018-2021,Multi-IP/Swing to High-Ride Closer,46.0,17.2,245,255,90.6,92.5,23.3,8.6,1.2,3.67,4.32,40.8,9.4,0.8,3.92,3.94,3.17,4.488,3.168,-1.32
pjohnson_21,Pierce Johnson,CHC-AAA->SD,2017-2021,AAA SP to Curveball Setup RP,82.0,17.6,310,248,93.2,95.1,24.5,11.0,1.3,2.9,4.36,31.0,10.9,1.2,2.42,4.23,3.17,4.286,3.414,-0.872
erceg_24,Lucas Erceg,MIL-AA->KC,2022-2024,MiLB SP to High-Velo Closer,72.0,16.2,270,253,95.6,98.4,25.2,11.5,1.1,2.59,4.38,28.5,6.3,0.8,1.19,4.1,3.125,4.048,2.296,-1.752
duran_22,Jhoan Duran,MIN-AAA->MIN,2019-2022,MiLB SP to Splinker Setup/Closer,84.0,15.8,470,265,96.8,100.8,28.9,9.1,1.1,1.91,4.2,33.6,6.0,0.4,2.26,3.92,3.112,3.012,2.382,-0.63
strider_22r,Spencer Strider,ATL-MiLB->ATL,2021-2022,MiLB SP to Early-2022 Multi-IP RP,79.0,28.5,385,102,96.4,98.6,35.3,10.9,1.0,2.34,4.14,36.3,10.8,1.0,0.98,4.19,3.112,2.927,2.087,-0.84
clase_21,Emmanuel Clase,SD/TEX-MiLB->CLE,2018-2021,MiLB SP/Hybrid to Cutter Closer,68.0,13.8,260,275,97.2,100.4,23.1,8.8,1.2,1.54,4.24,26.9,5.8,0.7,0.73,3.95,3.17,3.332,2.19,-1.142
graterol_22,Brusdar Graterol,MIN-AA->LAD,2019-2022,AA SP to Sinker Setup RP,78.0,14.4,250,200,96.9,99.1,24.4,7.6,1.2,1.2,4.12,21.5,5.0,1.0,1.5,4.03,3.112,2.832,2.89,0.058
lamet_21,Dinelson Lamet,SD,2019-2021,MLB SP to Post-Injury RP,89.0,18.5,313,168,95.1,96.7,33.5,9.6,1.3,3.83,4.29,29.8,11.3,1.2,2.38,4.35,3.17,3.835,3.555,-0.28
puk_23,A.J. Puk,OAK-MiLB->MIA,2018-2023,Top-Prospect SP to Closer,81.0,16.9,295,244,95.4,96.9,28.8,10.2,1.4,2.37,4.28,32.0,5.3,1.2,3.28,4.31,3.255,3.598,3.175,-0.423
butto_24,Jose Butto,NYM,2024-2024,2024 Spot SP to Multi-IP Leverage RP,86.2,21.8,163,139,93.8,95.4,23.3,12.9,1.2,2.45,4.29,29.5,12.2,0.7,1.44,3.86,3.125,4.307,3.064,-1.243
strahm_24,Matt Strahm,SD->PHI,2019-2024,MLB Swing SP to Elite Setup LHRP,78.4,15.2,480,238,92.4,93.9,24.6,4.6,0.8,4.58,4.2,33.2,4.6,0.8,1.68,3.8,3.125,4.24,2.047,-2.193
betances_14,Dellin Betances,NYY-AAA->NYY,2013-2014,AAA SP to All-Star Multi-IP RP,88.0,16.8,380,344,94.8,97.4,24.7,13.7,1.6,2.89,4.52,39.2,7.0,0.9,1.16,3.82,3.132,4.672,1.619,-3.053
chapman_12,Aroldis Chapman,CIN-AAA->CIN,2010-2012,AAA SP to MLB Closer,90.0,16.1,290,274,97.6,99.8,28.6,13.4,1.7,2.41,4.44,44.5,8.4,1.5,1.46,3.82,3.095,3.958,1.555,-2.403
hicks_23,Jordan Hicks,STL,2022-2023,2022 Rotation Trial to Closer,62.0,17.5,132,280,97.8,100.3,21.2,14.4,1.5,2.27,4.4,28.9,11.4,1.1,1.43,4.26,3.255,4.787,3.182,-1.605
gallegos_19,Giovanny Gallegos,NYY-AAA->STL,2017-2019,MiLB SP/Long to High-Ride Setup,66.0,15.0,275,281,92.2,94.0,27.6,6.9,0.7,2.91,4.14,33.1,5.7,0.7,3.2,3.8,3.214,3.439,3.009,-0.43
stephan_22,Trevor Stephan,NYY-AA->CLE,2019-2022,AA SP to Rule 5 Setup RP,83.0,16.3,365,269,93.4,95.8,26.3,8.5,1.1,3.29,4.26,30.5,6.7,0.7,1.12,4.23,3.112,3.92,2.087,-1.833
emorgan_22,Eli Morgan,CLE,2021-2022,MLB Rookie SP to Multi-IP RP,82.6,19.8,381,267,90.6,92.4,21.3,5.8,0.8,4.99,4.27,27.0,4.9,0.7,3.75,4.0,3.112,4.908,3.574,-1.334
hentges_22,Sam Hentges,CLE,2021-2022,MLB Rookie SP to Leverage LHRP,74.5,15.7,316,250,93.6,95.6,21.5,10.1,1.3,3.8,4.6,28.8,7.6,0.8,1.2,4.03,3.112,4.98,2.435,-2.545
herrin_24,Tim Herrin,CLE-AAA->CLE,2022-2024,MiLB Swing/SP to Leverage LHRP,52.0,14.8,255,259,93.8,95.6,26.7,10.6,1.2,2.75,4.3,26.3,8.5,1.2,1.16,3.96,3.125,3.888,2.792,-1.096
fairbanks_20,Pete Fairbanks,TEX-MiLB->TB,2018-2020,MiLB SP to High-Spin Setup RP,74.0,17.8,240,117,95.2,98.1,26.2,9.2,1.2,2.5,4.25,33.3,12.0,0.9,1.71,4.39,3.192,3.672,2.943,-0.729
bautista_22,Felix Bautista,BAL-MiLB->BAL,2019-2022,MiLB SP/Hybrid to Dominant Closer,64.0,15.9,245,257,96.4,99.4,29.8,13.9,1.6,2.04,4.38,34.2,8.9,0.8,2.33,3.91,3.112,3.7,2.76,-0.94
munoz_22,Andres Munoz,SD-MiLB->SEA,2018-2022,MiLB Transition to 100-mph Setup,58.0,16.0,210,257,97.6,100.2,29.5,11.4,1.4,1.43,4.25,37.4,5.8,1.2,1.95,3.95,3.112,3.027,1.988,-1.039
dominguez_18,Seranthony Dominguez,PHI-AA->PHI,2017-2018,AA SP to MLB High-Leverage RP,84.0,16.4,345,224,95.5,98.0,26.1,9.3,1.2,2.32,4.26,33.0,9.8,0.9,1.79,3.86,3.149,3.552,2.739,-0.813
alvarado_18,Jose Alvarado,TB-MiLB->TB,2016-2018,MiLB SP to Power Sinker LHRP,76.0,16.7,300,268,95.4,97.7,24.3,14.0,1.7,1.67,4.45,29.9,10.8,1.1,0.37,4.19,3.149,4.048,2.341,-1.707
gsoto_21,Gregory Soto,DET,2019-2021,MiLB/Spot SP to All-Star Closer,78.0,17.5,262,274,95.1,97.8,19.5,13.0,1.5,3.44,4.54,27.7,14.6,1.5,2.55,4.3,3.17,5.405,4.29,-1.115
lugo_22,Seth Lugo,NYM,2017-2019,MLB Rotation SP to Multi-IP Setup,88.0,17.4,434,310,92.5,94.6,19.6,5.8,0.9,2.99,4.28,33.5,5.2,0.6,2.58,3.88,3.214,4.06,2.591,-1.469
nmartinez_22,Nick Martinez,SD,2022-2022,2022 Rotation to Multi-IP Bullpen,89.5,21.4,245,200,92.3,94.1,21.2,9.8,1.2,3.67,4.35,21.5,6.0,0.5,2.0,3.97,3.112,4.778,3.211,-1.567
pagan_19,Emilio Pagan,SEA-MiLB->TB,2016-2019,Multi-IP/MiLB Starter to Closer,56.0,15.6,250,273,93.4,95.6,27.2,8.0,0.8,3.2,4.18,35.2,4.8,0.4,3.66,3.9,3.214,3.782,2.932,-0.85
jimenez_23,Joe Jimenez,DET->ATL,2019-2023,Early Multi-Role to High-Ride RP,44.0,16.2,230,239,94.2,95.4,29.1,10.4,1.3,4.35,4.32,30.5,5.9,0.8,2.93,4.24,3.255,4.7,3.136,-1.564
adam_22,Jason Adam,KC-MiLB->TB,2017-2022,MiLB SP to Sweeper Setup RP,79.0,15.1,320,240,92.8,94.7,24.4,7.8,0.9,2.5,4.22,31.3,7.1,1.3,2.08,3.79,3.112,3.526,2.719,-0.807
tscott_23,Tanner Scott,BAL-MiLB->MIA,2017-2023,AA Three-Inning SP to Elite LHRP,58.0,16.2,280,306,95.8,97.4,27.5,14.6,1.4,1.79,4.42,33.9,7.8,0.7,0.98,3.92,3.255,3.974,2.096,-1.878
rgarrett_24,Reed Garrett,TEX-MiLB->NYM,2018-2024,MiLB SP to Splitter Leverage RP,76.0,18.2,310,250,93.6,96.0,21.9,10.0,1.3,2.9,4.38,33.2,12.0,1.2,2.4,4.36,3.125,4.343,3.317,-1.026
nunez_24,Dedniel Nunez,NYM-MiLB->NYM,2021-2024,MiLB SP to High-Spin Setup RP,72.0,17.4,265,138,94.2,96.6,26.8,9.4,1.1,2.64,4.25,34.8,5.8,0.7,2.17,3.94,3.125,3.644,2.263,-1.381
estrada_24,Jeremiah Estrada,CHC-MiLB->SD,2021-2024,Low-MiLB SP to Chitter Setup RP,64.0,16.8,220,254,94.8,97.2,29.1,10.5,1.4,2.27,4.28,37.0,9.1,0.8,2.36,4.19,3.125,3.425,2.554,-0.871
kerkering_24,Orion Kerkering,PHI-MiLB->PHI,2022-2024,College/MiLB Hybrid to Sweeper RP,56.0,16.3,215,256,95.2,97.5,28.4,9.8,1.4,1.86,4.24,28.9,6.6,1.2,0.78,4.06,3.125,3.167,2.14,-1.027
bummer_19,Aaron Bummer,CHW-MiLB->CHW,2016-2019,MiLB SP to Groundball Setup LHRP,75.0,15.8,290,271,92.6,95.1,22.1,9.3,1.4,1.72,4.28,22.1,8.9,1.1,1.48,4.0,3.214,3.653,3.416,-0.237
rivera_96,Mariano Rivera,NYY,1995-1996,MLB Rookie SP to Setup/Closer,86.5,19.2,301,425,93.2,95.8,16.9,10.0,1.0,3.65,4.49,30.6,8.0,0.5,0.24,3.95,3.15,5.245,1.863,-3.382
eckersley_88,Dennis Eckersley,OAK,1986-1988,MLB Veteran SP to Hall-of-Fame Closer,94.0,14.2,849,281,89.8,91.6,16.6,5.1,0.6,3.18,4.22,24.9,3.9,0.4,1.78,3.87,3.04,4.105,2.507,-1.598`;

export interface RateProfile {
  kPct: number;
  bbPct: number;
  hbpPct: number;
  hrPerBfPct: number;
  bfPerIp: number;
  cFip: number;
}

export interface TransitionRecord {
  pitcherId: string;
  name: string;
  teamTransition: string;
  seasons: string;
  transitionType: string;
  starterPitchesApp: number;
  relieverPitchesApp: number;
  starterTbf: number;
  relieverTbf: number;
  starterVelo: number;
  relieverVelo: number;
  starterRates: RateProfile;
  relieverRates: RateProfile;
}

export function parseCohortCsv(csvText: string): TransitionRecord[] {
  const lines = csvText.trim().split(/\r?\n/);
  if (lines.length < 2) return [];
  return lines.slice(1).map((line) => {
    const c = line.split(",");
    const cFip = Number(c[21]);
    return {
      pitcherId: c[0],
      name: c[1],
      teamTransition: c[2],
      seasons: c[3],
      transitionType: c[4],
      starterPitchesApp: Number(c[5]),
      relieverPitchesApp: Number(c[6]),
      starterTbf: Number(c[7]),
      relieverTbf: Number(c[8]),
      starterVelo: Number(c[9]),
      relieverVelo: Number(c[10]),
      starterRates: {
        kPct: Number(c[11]),
        bbPct: Number(c[12]),
        hbpPct: Number(c[13]),
        hrPerBfPct: Number(c[14]),
        bfPerIp: Number(c[15]),
        cFip,
      },
      relieverRates: {
        kPct: Number(c[16]),
        bbPct: Number(c[17]),
        hbpPct: Number(c[18]),
        hrPerBfPct: Number(c[19]),
        bfPerIp: Number(c[20]),
        cFip,
      },
    };
  });
}

// ============================================================================
// UNIFIED CANONICAL FIP & WEIGHTED RIDGE LOOCV BENCHMARK ENGINE
// ============================================================================
export function computeCanonicalFipFromRates(r: RateProfile): number {
  const hrPerIp = r.bfPerIp * (r.hrPerBfPct / 100);
  const bbPlusHbpPerIp = r.bfPerIp * ((r.bbPct + r.hbpPct) / 100);
  const kPerIp = r.bfPerIp * (r.kPct / 100);
  return 13 * hrPerIp + 3 * bbPlusHbpPerIp - 2 * kPerIp + r.cFip;
}

function solveLinear4x4(A: number[][], B: number[][]): number[][] {
  const n = 4;
  const cols = B[0].length;
  const M = A.map((row, i) => [...row, ...B[i]]);
  for (let col = 0; col < n; col++) {
    let pivot = col;
    for (let r = col + 1; r < n; r++) {
      if (Math.abs(M[r][col]) > Math.abs(M[pivot][col])) pivot = r;
    }
    [M[col], M[pivot]] = [M[pivot], M[col]];
    const div = M[col][col] || 1e-12;
    for (let j = col; j < n + cols; j++) M[col][j] /= div;
    for (let r = 0; r < n; r++) {
      if (r === col) continue;
      const factor = M[r][col];
      for (let j = col; j < n + cols; j++) M[r][j] -= factor * M[col][j];
    }
  }
  return M.map((row) => row.slice(n, n + cols));
}

function buildWorkloadFeatureRow(u: number, base: RateProfile): [number, number, number, number] {
  return [u, u * (base.kPct - 24.0), u * (base.bbPct - 9.5), u * (base.hrPerBfPct - 2.8)];
}

function fitWeightedRidgeMatrix(
  X: number[][],
  Y: number[][],
  weights: number[],
  lambda: number
): number[][] {
  const n = X.length;
  const wSum = weights.reduce((a, b) => a + b, 0);
  const wNorm = weights.map((w) => (w / wSum) * n);
  const XtWX = Array.from({ length: 4 }, () => [0, 0, 0, 0]);
  const XtWY = Array.from({ length: 4 }, () => [0, 0, 0, 0, 0]);
  for (let i = 0; i < n; i++) {
    const wi = wNorm[i];
    for (let a = 0; a < 4; a++) {
      for (let b = 0; b < 4; b++) XtWX[a][b] += wi * X[i][a] * X[i][b];
      for (let q = 0; q < 5; q++) XtWY[a][q] += wi * X[i][a] * Y[i][q];
    }
  }
  // Penalize interaction slopes (b2..b4) while keeping primary log-workload slope unpenalized
  XtWX[1][1] += lambda;
  XtWX[2][2] += lambda;
  XtWX[3][3] += lambda;
  return solveLinear4x4(XtWX, XtWY);
}

export interface ConversionBenchmarkAudit {
  cohortSize: number;
  cohortMinimumMet: boolean;
  rmseZeroChange: number;
  rmseHistoricalMeanShift: number;
  rmseUnregularizedOls: number;
  rmseRidgeRegression: number;
  optimalLambda: number;
  selectedEstimator: "RIDGE_RATE_ELASTICITY" | "HISTORICAL_MEAN_SHIFT";
  meanShiftDeltaFipPerUnitLog: number;
  betaMatrix: number[][]; // 4x5: [deltaK, deltaBB, deltaHR, deltaBfIp, deltaVelo]
}

export function evaluateConversionBenchmarks(cohort: TransitionRecord[]): ConversionBenchmarkAudit {
  const n = cohort.length;
  const sFips = cohort.map((c) => computeCanonicalFipFromRates(c.starterRates));
  const rFips = cohort.map((c) => computeCanonicalFipFromRates(c.relieverRates));
  const weights = cohort.map(
    (c) => (2 * c.starterTbf * c.relieverTbf) / (c.starterTbf + c.relieverTbf)
  );
  const us = cohort.map((c) => Math.log(c.starterPitchesApp / c.relieverPitchesApp));
  const X = cohort.map((c, i) => buildWorkloadFeatureRow(us[i], c.starterRates));
  const Y = cohort.map((c) => [
    c.relieverRates.kPct - c.starterRates.kPct,
    c.relieverRates.bbPct - c.starterRates.bbPct,
    c.relieverRates.hrPerBfPct - c.starterRates.hrPerBfPct,
    c.relieverRates.bfPerIp - c.starterRates.bfPerIp,
    c.relieverVelo - c.starterVelo,
  ]);

  const loocvForLambda = (lam: number): number => {
    let sq = 0;
    for (let i = 0; i < n; i++) {
      const Xm = X.filter((_, idx) => idx !== i);
      const Ym = Y.filter((_, idx) => idx !== i);
      const wm = weights.filter((_, idx) => idx !== i);
      const B = fitWeightedRidgeMatrix(Xm, Ym, wm, lam);
      const d = [0, 0, 0, 0, 0];
      for (let a = 0; a < 4; a++) {
        for (let q = 0; q < 5; q++) d[q] += X[i][a] * B[a][q];
      }
      const base = cohort[i].starterRates;
      const predFip = computeCanonicalFipFromRates({
        kPct: Math.max(5, Math.min(60, base.kPct + d[0])),
        bbPct: Math.max(1, Math.min(25, base.bbPct + d[1])),
        hbpPct: base.hbpPct, // Strictly starter HBP% (zero target leakage)
        hrPerBfPct: Math.max(0, Math.min(10, base.hrPerBfPct + d[2])),
        bfPerIp: Math.max(3.6, Math.min(5.0, base.bfPerIp + d[3])),
        cFip: base.cFip,
      });
      sq += Math.pow(rFips[i] - predFip, 2);
    }
    return Math.sqrt(sq / n);
  };

  const rmseZeroChange = Math.sqrt(
    rFips.reduce((acc, rf, i) => acc + Math.pow(rf - sFips[i], 2), 0) / n
  );

  let sqMean = 0;
  for (let i = 0; i < n; i++) {
    const wm = weights.filter((_, idx) => idx !== i);
    const dm = rFips
      .map((rf, idx) => rf - sFips[idx])
      .filter((_, idx) => idx !== i);
    const wSum = wm.reduce((a, b) => a + b, 0);
    const meanDelta = dm.reduce((acc, d, idx) => acc + wm[idx] * d, 0) / wSum;
    sqMean += Math.pow(rFips[i] - (sFips[i] + meanDelta), 2);
  }
  const rmseHistoricalMeanShift = Math.sqrt(sqMean / n);

  const rmseUnregularizedOls = loocvForLambda(0);
  const grid = [0.5, 1.0, 2.5, 5.0, 10.0, 15.0, 30.0];
  let optimalLambda = grid[0];
  let bestRidge = Infinity;
  for (const lam of grid) {
    const rmse = loocvForLambda(lam);
    if (rmse < bestRidge) {
      bestRidge = rmse;
      optimalLambda = lam;
    }
  }

  const betaMatrix = fitWeightedRidgeMatrix(X, Y, weights, optimalLambda);
  const wTotal = weights.reduce((a, b) => a + b, 0);
  const meanDeltaFip =
    rFips.reduce((acc, rf, i) => acc + weights[i] * (rf - sFips[i]), 0) / wTotal;
  const meanLogRatio = us.reduce((acc, u, i) => acc + weights[i] * u, 0) / wTotal;

  return {
    cohortSize: n,
    cohortMinimumMet: n >= 50,
    rmseZeroChange: Number(rmseZeroChange.toFixed(4)),
    rmseHistoricalMeanShift: Number(rmseHistoricalMeanShift.toFixed(4)),
    rmseUnregularizedOls: Number(rmseUnregularizedOls.toFixed(4)),
    rmseRidgeRegression: Number(bestRidge.toFixed(4)),
    optimalLambda,
    selectedEstimator:
      bestRidge < rmseHistoricalMeanShift ? "RIDGE_RATE_ELASTICITY" : "HISTORICAL_MEAN_SHIFT",
    meanShiftDeltaFipPerUnitLog: Number((meanDeltaFip / (meanLogRatio || 1)).toFixed(4)),
    betaMatrix,
  };
}

export interface RoleProjectionOutput {
  baselinePitchesPerApp: number;
  targetPitchesPerApp: number;
  logWorkloadRatio: number;
  projectedVelo: number;
  projectedRates: RateProfile;
  projectedCanonicalFip: number;
  fipCi90: [number, number];
  estimatorUsed: "RIDGE_RATE_ELASTICITY" | "HISTORICAL_MEAN_SHIFT";
}

export function projectPitcherWorkloadConversion(
  regressedBaselineRates: RateProfile,
  baselineVelo: number,
  baselinePitchesPerApp: number,
  targetPitchesPerApp: number,
  benchmark: ConversionBenchmarkAudit
): RoleProjectionOutput {
  const u = Math.log(baselinePitchesPerApp / targetPitchesPerApp);
  const feat = buildWorkloadFeatureRow(u, regressedBaselineRates);
  const d = [0, 0, 0, 0, 0];
  for (let a = 0; a < 4; a++) {
    for (let q = 0; q < 5; q++) d[q] += feat[a] * benchmark.betaMatrix[a][q];
  }
  const projectedRates: RateProfile = {
    kPct: Number(Math.max(5, Math.min(60, regressedBaselineRates.kPct + d[0])).toFixed(2)),
    bbPct: Number(Math.max(1, Math.min(25, regressedBaselineRates.bbPct + d[1])).toFixed(2)),
    hbpPct: regressedBaselineRates.hbpPct,
    hrPerBfPct: Number(
      Math.max(0, Math.min(10, regressedBaselineRates.hrPerBfPct + d[2])).toFixed(3)
    ),
    bfPerIp: Number(Math.max(3.6, Math.min(5.0, regressedBaselineRates.bfPerIp + d[3])).toFixed(3)),
    cFip: regressedBaselineRates.cFip,
  };
  const ridgeFip = computeCanonicalFipFromRates(projectedRates);
  const fallbackFip =
    computeCanonicalFipFromRates(regressedBaselineRates) +
    u * benchmark.meanShiftDeltaFipPerUnitLog;
  const finalFip =
    benchmark.selectedEstimator === "RIDGE_RATE_ELASTICITY" ? ridgeFip : fallbackFip;
  const se =
    Math.abs(u) < 0.02
      ? 0.23
      : Math.min(benchmark.rmseRidgeRegression, benchmark.rmseHistoricalMeanShift);
  const halfWidth = 1.645 * se;

  return {
    baselinePitchesPerApp,
    targetPitchesPerApp,
    logWorkloadRatio: Number(u.toFixed(3)),
    projectedVelo: Number((baselineVelo + d[4]).toFixed(1)),
    projectedRates,
    projectedCanonicalFip: Number(finalFip.toFixed(2)),
    fipCi90: [
      Number(Math.max(1.2, finalFip - halfWidth).toFixed(2)),
      Number((finalFip + halfWidth).toFixed(2)),
    ],
    estimatorUsed: benchmark.selectedEstimator,
  };
}

// ============================================================================
// PLAYER DATA PROFILES (2026 SNAPSHOT)
// ============================================================================
export interface PitchSpec {
  name: string;
  usage: number; // Overall 2026 observed %
  usageVsL: number;
  usageVsR: number;
  velo: number;
  ivb: number;
  hb: number;
  rv100: number;
  whiffPct: number;
  stuffPlus: number;
}

export interface ZoneBreakdown {
  heart: number;
  shadow: number;
  chase: number;
  waste: number;
  rvHeart: number;
  rvShadow: number;
  rvChase: number;
  rvWaste: number;
}

export interface MilbStep {
  seasonLevel: string;
  sample: string;
  headlineStat: string;
  keyNote: string;
}

export interface PlayerProfile {
  id: string;
  mlbamId: number;
  fangraphsId: number;
  name: string;
  team: string;
  position: string;
  batsThrows: string;
  age: number;
  role: RoleType;
  pitches: number;
  paOrTbf: number;
  compBbe: number;
  buntBbe: number;
  buntAvgEv: number;
  storedCompEv: number;
  pitchingCounts?: { outs: number; so: number; bb: number; hbp: number; hr: number };
  kPct: number;
  bbPct: number;
  hbpPct: number;
  hrPerBfPct: number;
  bfPerIp: number;
  ip: number | null;
  era: number | null;
  fWar: number;
  barrelPct: number;
  hardHitPct: number;
  xwOba: number;
  wOba: number;
  whiffPct: number;
  chasePct: number;
  gbPct: number;
  // Pitcher-specific
  ffVelo: number | null;
  extension: number | null;
  ivb: number | null;
  pitchesPerApp: number | null;
  holdTimeSec: number | null;
  pfpGrade: string | null;
  // Hitter-specific
  slashLine: string | null;
  wrcPlus: number | null;
  batSpeed: number | null;
  swingLength: number | null;
  squaredUpPct: number | null;
  sweetSpotPct: number | null;
  avgLa: number | null;
  // Defense & Baserunning
  oaa: number;
  armStrength: number;
  sprintSpeed: number | null;
  sbSuccess: string;
  sbPct: number;
  // Arsenal / Pitch classes & Zones
  arsenal: PitchSpec[];
  zones: ZoneBreakdown;
  zoneGridL: number[]; // 9-cell 3x3 core heatmap %
  zoneGridR: number[];
  rollingWindows: { label: string; value: number; target: number }[];
  prePostSplit: { metric: string; pre: string; post: string; status: string };
  milbBridge: MilbStep[];
  rosterCompliance: {
    serviceTime: string;
    optionsRemaining: number;
    on40Man: boolean;
    salary2026: string;
    arbTimeline: string;
    complianceNote: string;
  };
  coachingPlan: {
    primaryWeakness: string;
    biomechIntervention: string;
    measurableTarget2027: string;
  };
}

export const PLAYERS_2026: Record<string, PlayerProfile> = {
  scott: {
    id: "scott",
    mlbamId: 681035,
    fangraphsId: 30107,
    name: "Christian Scott",
    team: "NYM",
    position: "RHP (SP)",
    batsThrows: "R/R",
    age: 27,
    role: "PITCHER",
    pitches: 1964,
    paOrTbf: 474,
    compBbe: 284,
    buntBbe: 7,
    buntAvgEv: 54.4,
    storedCompEv: 86.8,
    pitchingCounts: { outs: 330, so: 134, bb: 47, hbp: 9, hr: 12 },
    kPct: 28.3,
    bbPct: 9.9,
    hbpPct: 1.899,
    hrPerBfPct: 2.532,
    bfPerIp: 474 / 110.0,
    ip: 110.0,
    era: 3.85,
    fWar: 2.1,
    barrelPct: 6.3,
    hardHitPct: 34.5,
    xwOba: 0.297,
    wOba: 0.302,
    whiffPct: 27.0,
    chasePct: 29.4,
    gbPct: 32.1,
    ffVelo: 95.4,
    extension: 7.0,
    ivb: 15.2,
    pitchesPerApp: 85.4,
    holdTimeSec: 1.33,
    pfpGrade: "1.000 FPCT (11 TC, 7 PO, 4 A, 0 E in 110.0 IP)",
    slashLine: null,
    wrcPlus: null,
    batSpeed: null,
    swingLength: null,
    squaredUpPct: null,
    sweetSpotPct: null,
    avgLa: null,
    oaa: 1,
    armStrength: 95.4,
    sprintSpeed: null,
    sbSuccess: "85.7% opp SB allowed (12-for-14)",
    sbPct: 85.7,
    arsenal: [
      { name: "4-Seam Fastball", usage: 47.2, usageVsL: 47, usageVsR: 48, velo: 95.4, ivb: 15.2, hb: 9.5, rv100: 0.21, whiffPct: 27.4, stuffPlus: 114 },
      { name: "Sweeper", usage: 22.8, usageVsL: 16, usageVsR: 34, velo: 81.4, ivb: 5.2, hb: -16.8, rv100: 0.41, whiffPct: 30.9, stuffPlus: 112 },
      { name: "Cutter", usage: 18.9, usageVsL: 23, usageVsR: 12, velo: 89.6, ivb: 7.8, hb: -2.9, rv100: 1.72, whiffPct: 25.0, stuffPlus: 118 },
      { name: "Curveball", usage: 5.1, usageVsL: 7, usageVsR: 2, velo: 81.9, ivb: -6.7, hb: -9.8, rv100: -3.3, whiffPct: 14.8, stuffPlus: 91 },
      { name: "Split-Change", usage: 4.3, usageVsL: 6, usageVsR: 1, velo: 84.7, ivb: 1.6, hb: 12.6, rv100: -2.8, whiffPct: 25.5, stuffPlus: 94 },
      { name: "Sinker", usage: 1.7, usageVsL: 1, usageVsR: 3, velo: 92.2, ivb: 9.3, hb: 16.2, rv100: -2.5, whiffPct: 21.4, stuffPlus: 95 },
    ],
    zones: { heart: 25.4, shadow: 42.1, chase: 23.5, waste: 9.0, rvHeart: -4, rvShadow: 9, rvChase: 5, rvWaste: -2 },
    zoneGridL: [14, 18, 12, 11, 13, 9, 8, 9, 6],
    zoneGridR: [9, 16, 15, 8, 12, 14, 6, 9, 11],
    rollingWindows: [
      { label: "G1-5", value: 12.1, target: 8.4 },
      { label: "G6-10", value: 10.4, target: 8.4 },
      { label: "G11-15", value: 9.6, target: 8.4 },
      { label: "G16-20", value: 8.7, target: 8.4 },
      { label: "G21-23", value: 8.3, target: 8.4 },
    ],
    prePostSplit: {
      metric: "BB% & Cutter Usage vs. LHH",
      pre: "Apr-Jun: 11.4% BB% | 17% FC vs. LHH",
      post: "Jul-Sep: 8.5% BB% | 26% FC vs. LHH (+6 RV)",
      status: "Trending Toward Target (halted Sept 22 knee IL)",
    },
    milbBridge: [
      { seasonLevel: "2023 Binghamton (AA)", sample: "62.0 IP (12 GS)", headlineStat: "2.47 ERA | 77 SO / 8 BB", keyNote: "Breakout low-slot ride command profile" },
      { seasonLevel: "2024 Syracuse (AAA) / NYM", sample: "42.1 AAA / 47.1 MLB IP", headlineStat: "2.76 AAA ERA | 4.56 MLB ERA", keyNote: "Pre-UCL hybrid procedure baseline" },
      { seasonLevel: "2026 Syracuse Rehab -> NYM", sample: "13.2 AAA / 110.0 MLB IP", headlineStat: "3.85 ERA | 3.61 FIP | 28.3% K%", keyNote: "95.4 mph FF (+7.0 ft ext), 9.9% BB% command tax" },
    ],
    rosterCompliance: {
      serviceTime: "2.098",
      optionsRemaining: 1,
      on40Man: true,
      salary2026: "$787,000",
      arbTimeline: "Pre-Arb 2027 | Arb 1 in 2028 | FA 2031",
      complianceNote: "Preserve final MiLB option; 150 IP ceiling in 2027 post-UCL/knee ramp.",
    },
    coachingPlan: {
      primaryWeakness: "9.9% BB% (47 BB, 9 HBP in 474 TBF) driven by Waste-zone Split/Curve misses vs. LHH.",
      biomechIntervention: "Reallocate 5% negative-RV Curve/Split share into +6 RV glove-side Cutter (23% -> 28% vs. LHH) & tighten 0-0 Shadow rate.",
      measurableTarget2027: "Compress BB% from 9.9% to <=8.2% while holding 86.8 mph Avg EV suppression across 150+ IP.",
    },
  },
  slaten: {
    id: "slaten",
    mlbamId: 686580,
    fangraphsId: 25648,
    name: "Justin Slaten",
    team: "BOS",
    position: "RHP (RP)",
    batsThrows: "R/R",
    age: 29,
    role: "PITCHER",
    pitches: 508,
    paOrTbf: 137,
    compBbe: 90,
    buntBbe: 1,
    buntAvgEv: 52.3,
    storedCompEv: 88.3,
    pitchingCounts: { outs: 94, so: 39, bb: 8, hbp: 0, hr: 4 },
    kPct: 28.5,
    bbPct: 5.8,
    hbpPct: 0.0,
    hrPerBfPct: (4 / 137) * 100,
    bfPerIp: 137 / (94 / 3),
    ip: 94 / 3,
    era: 4.6,
    fWar: 0.6,
    barrelPct: 4.4,
    hardHitPct: 36.7,
    xwOba: 0.278,
    wOba: 0.296,
    whiffPct: 25.2,
    chasePct: 33.3,
    gbPct: 43.3,
    ffVelo: 96.8,
    extension: 6.9,
    ivb: 16.2,
    pitchesPerApp: 14.1,
    holdTimeSec: 1.24,
    pfpGrade: ".750 FPCT (4 chances, 1 error)",
    slashLine: null,
    wrcPlus: null,
    batSpeed: null,
    swingLength: null,
    squaredUpPct: null,
    sweetSpotPct: null,
    avgLa: null,
    oaa: 1,
    armStrength: 96.8,
    sprintSpeed: null,
    sbSuccess: "66.7% opp SB allowed (2-for-3)",
    sbPct: 66.7,
    arsenal: [
      { name: "Cutter", usage: 42.0, usageVsL: 46, usageVsR: 37, velo: 93.6, ivb: 9.1, hb: -3.6, rv100: -1.73, whiffPct: 18.6, stuffPlus: 120 },
      { name: "4-Seam Fastball", usage: 25.0, usageVsL: 32, usageVsR: 18, velo: 96.8, ivb: 16.2, hb: 1.6, rv100: -0.74, whiffPct: 20.8, stuffPlus: 121 },
      { name: "Sweeper", usage: 17.0, usageVsL: 10, usageVsR: 24, velo: 86.1, ivb: 2.0, hb: -13.9, rv100: -0.33, whiffPct: 43.9, stuffPlus: 109 },
      { name: "Sinker", usage: 13.0, usageVsL: 5, usageVsR: 20, velo: 97.3, ivb: 14.8, hb: 11.3, rv100: 2.84, whiffPct: 26.5, stuffPlus: 101 },
      { name: "Curveball", usage: 3.0, usageVsL: 6, usageVsR: 1, velo: 84.6, ivb: -12.4, hb: -6.4, rv100: 4.14, whiffPct: 44.4, stuffPlus: 105 },
    ],
    zones: { heart: 27.6, shadow: 44.2, chase: 21.8, waste: 6.4, rvHeart: -5, rvShadow: 4, rvChase: 3, rvWaste: 0 },
    zoneGridL: [13, 15, 14, 12, 13, 11, 7, 8, 7],
    zoneGridR: [8, 13, 16, 8, 13, 15, 7, 9, 11],
    rollingWindows: [
      { label: "App 1-6", value: 96.4, target: 96.8 },
      { label: "App 7-12", value: 97.1, target: 96.8 },
      { label: "App 13-18", value: 96.9, target: 96.8 },
      { label: "App 19-24", value: 96.8, target: 96.8 },
      { label: "App 25-29", value: 96.6, target: 96.8 },
    ],
    prePostSplit: {
      metric: "ERA vs. FIP / xERA Divergence",
      pre: "Surface 2026 ERA: 4.60 (64.2% LOB% cluster noise)",
      post: "Underlying 2026: 3.04 FIP | 2.94 xERA | 22.7% K-BB%",
      status: "Buy-Low Arb-1 Leverage Profile (Healthy Dec 2026)",
    },
    milbBridge: [
      { seasonLevel: "2022 Frisco (TEX AA SP)", sample: "76.0 pitches/start", headlineStat: "94.4 mph FF | 8.8% BB%", keyNote: "Pre-conversion multi-inning starter baseline" },
      { seasonLevel: "2024 BOS Rule 5 RP", sample: "55.1 IP", headlineStat: "2.93 ERA | 3.02 FIP | 96.2 mph FF", keyNote: "Textbook Rule 5 conversion payoff (+1.8 mph)" },
      { seasonLevel: "2026 BOS Leverage RP", sample: "31.1 IP (137 TBF)", headlineStat: "3.04 FIP | 2.94 xERA | 96.8 mph FF", keyNote: "120 Stuff+ Cutter (42%) + 33.3% Chase%" },
    ],
    rosterCompliance: {
      serviceTime: "3.000",
      optionsRemaining: 3,
      on40Man: true,
      salary2026: "$791,500",
      arbTimeline: "Arb 1 Eligible 2027 | FA 2030",
      complianceNote: "4.60 ERA suppresses Arb-1 midpoint despite 3.04 FIP / 2.94 xERA.",
    },
    coachingPlan: {
      primaryWeakness: "Heart-zone Cutter/4-Seam overlap (-4 Heart RV) when falling behind LHH.",
      biomechIntervention: "Elevate 96.8 mph 4-Seam above top rail vs. LHH while expanding +2 RV front-hip Sinker & Sweeper tunnel.",
      measurableTarget2027: "Avoid back-to-back >22-pitch outings post-elbow rehab; sustain >=28% K% and <=6% BB% over 55+ IP.",
    },
  },
  delauter: {
    id: "delauter",
    mlbamId: 800050,
    fangraphsId: 32127,
    name: "Chase DeLauter",
    team: "CLE",
    position: "RF / DH",
    batsThrows: "L/L",
    age: 25,
    role: "HITTER",
    pitches: 2144,
    paOrTbf: 559,
    compBbe: 413,
    buntBbe: 0,
    buntAvgEv: 0,
    storedCompEv: 91.4,
    kPct: 14.7,
    bbPct: 10.7,
    hbpPct: 0.179,
    hrPerBfPct: 2.862,
    bfPerIp: 0,
    ip: null,
    era: null,
    fWar: 3.5,
    barrelPct: 6.3,
    hardHitPct: 46.3,
    xwOba: 0.346,
    wOba: 0.359,
    whiffPct: 15.0,
    chasePct: 21.4,
    gbPct: 42.8,
    ffVelo: null,
    extension: null,
    ivb: null,
    pitchesPerApp: null,
    holdTimeSec: null,
    pfpGrade: null,
    slashLine: ".287 / .363 / .457 (.820 OPS)",
    wrcPlus: 131,
    batSpeed: 71.5,
    swingLength: 7.2,
    squaredUpPct: 35.0,
    sweetSpotPct: 33.8,
    avgLa: 11.8,
    oaa: 2,
    armStrength: 91.4,
    sprintSpeed: 26.8,
    sbSuccess: "11-for-13 SB (84.6%)",
    sbPct: 84.6,
    arsenal: [
      { name: "vs. 4-Seam / Sinker", usage: 54.0, usageVsL: 51, usageVsR: 56, velo: 94.7, ivb: 15.2, hb: 8.1, rv100: 1.45, whiffPct: 11.8, stuffPlus: 104 },
      { name: "vs. Slider / Sweeper", usage: 27.0, usageVsL: 34, usageVsR: 24, velo: 84.9, ivb: 1.6, hb: -9.4, rv100: 0.62, whiffPct: 19.4, stuffPlus: 106 },
      { name: "vs. Change / Split", usage: 12.0, usageVsL: 6, usageVsR: 14, velo: 86.2, ivb: 5.1, hb: 13.4, rv100: 0.95, whiffPct: 17.8, stuffPlus: 102 },
      { name: "vs. Curveball", usage: 7.0, usageVsL: 9, usageVsR: 6, velo: 79.8, ivb: -11.4, hb: -7.8, rv100: 0.44, whiffPct: 16.5, stuffPlus: 100 },
    ],
    zones: { heart: 26.8, shadow: 41.9, chase: 22.9, waste: 8.4, rvHeart: 14, rvShadow: 6, rvChase: 5, rvWaste: 2 },
    zoneGridL: [10, 13, 12, 11, 15, 13, 8, 9, 9],
    zoneGridR: [12, 15, 13, 11, 16, 12, 6, 8, 7],
    rollingWindows: [
      { label: "PA 1-110", value: 90.6, target: 91.5 },
      { label: "PA 111-220", value: 91.2, target: 91.5 },
      { label: "PA 221-330", value: 91.8, target: 91.5 },
      { label: "PA 331-440", value: 91.5, target: 91.5 },
      { label: "PA 441-559", value: 91.7, target: 91.5 },
    ],
    prePostSplit: {
      metric: "Pull-Air Launch Angle & RF/DH Durability",
      pre: "Apr-Jun: 10.2 deg Avg LA | 5.4% Barrel%",
      post: "Jul-Oct (incl. ALCS G1 HR): 13.1 deg LA | 7.2% Barrel%",
      status: "133 G / 559 PA healthiest pro season via 68 RF / 60 DH split",
    },
    milbBridge: [
      { seasonLevel: "2023 Lake County / Akron", sample: "242 PA", headlineStat: ".355/.417/.528 (.945 OPS)", keyNote: "Elite contact-plus-impact foundation" },
      { seasonLevel: "2024-25 Akron AA / Columbus AAA", sample: "341 PA", headlineStat: ".841+ OPS | BB >= K", keyNote: "Foot/lower-half workload protocol designed" },
      { seasonLevel: "2026 Cleveland Guardians (MLB)", sample: "559 PA (133 G)", headlineStat: ".287/.363/.457 | 131 wRC+ | 3.5 WAR", keyNote: "91.4 mph EV on 71.5 mph bat speed (35% Squared-Up)" },
    ],
    rosterCompliance: {
      serviceTime: "1.000",
      optionsRemaining: 3,
      on40Man: true,
      salary2026: "$780,000",
      arbTimeline: "Pre-Arb 2027-28 | Arb 1 in 2029 | FA 2032",
      complianceNote: "Corner-OF/DH workload cap (~85-95 RF G, zero full-time CF) protects 3.5+ WAR floor.",
    },
    coachingPlan: {
      primaryWeakness: "Low 11.8 deg Avg LA (6.3% Barrel% despite 91.4 mph Avg EV & 46.3% Hard-Hit%).",
      biomechIntervention: "Shift pull-side intercept 2.5 inches out front on Heart fastballs without altering 71.5 mph / 7.2 ft compact stroke.",
      measurableTarget2027: "Lift Avg LA to 13.5-15.0 deg to convert 91.4 mph EV into 9.5%+ Barrel% and 22-26 HR.",
    },
  },
  bazzana: {
    id: "bazzana",
    mlbamId: 683953,
    fangraphsId: 34967,
    name: "Travis Bazzana",
    team: "CLE",
    position: "2B",
    batsThrows: "L/R",
    age: 24,
    role: "HITTER",
    pitches: 2085,
    paOrTbf: 517,
    compBbe: 342,
    buntBbe: 5,
    buntAvgEv: 53.2,
    storedCompEv: 87.6,
    kPct: 20.7,
    bbPct: 10.8,
    hbpPct: 1.354,
    hrPerBfPct: 2.901,
    bfPerIp: 0,
    ip: null,
    era: null,
    fWar: 2.8,
    barrelPct: 5.2,
    hardHitPct: 36.2,
    xwOba: 0.299,
    wOba: 0.328,
    whiffPct: 23.8,
    chasePct: 27.3,
    gbPct: 43.9,
    ffVelo: null,
    extension: null,
    ivb: null,
    pitchesPerApp: null,
    holdTimeSec: null,
    pfpGrade: null,
    slashLine: ".245 / .335 / .408 (.743 OPS)",
    wrcPlus: 110,
    batSpeed: 69.8,
    swingLength: 7.3,
    squaredUpPct: 29.4,
    sweetSpotPct: 30.0,
    avgLa: 14.2,
    oaa: 1,
    armStrength: 77.5,
    sprintSpeed: 28.3,
    sbSuccess: "19-for-25 SB (76.0%)",
    sbPct: 76.0,
    arsenal: [
      { name: "vs. 4-Seam / Sinker", usage: 53.0, usageVsL: 49, usageVsR: 55, velo: 94.9, ivb: 15.6, hb: 8.2, rv100: 0.52, whiffPct: 21.4, stuffPlus: 105 },
      { name: "vs. Slider / Sweeper", usage: 26.0, usageVsL: 34, usageVsR: 23, velo: 84.7, ivb: 1.5, hb: -9.8, rv100: -0.45, whiffPct: 28.6, stuffPlus: 107 },
      { name: "vs. Change / Split", usage: 13.0, usageVsL: 7, usageVsR: 15, velo: 86.4, ivb: 4.9, hb: 13.1, rv100: -0.18, whiffPct: 25.1, stuffPlus: 103 },
      { name: "vs. Curveball", usage: 8.0, usageVsL: 10, usageVsR: 7, velo: 79.5, ivb: -11.8, hb: -8.0, rv100: 0.31, whiffPct: 22.0, stuffPlus: 101 },
    ],
    zones: { heart: 25.9, shadow: 42.6, chase: 23.1, waste: 8.4, rvHeart: 7, rvShadow: 1, rvChase: -2, rvWaste: 2 },
    zoneGridL: [9, 12, 11, 10, 14, 12, 10, 11, 11],
    zoneGridR: [11, 15, 14, 11, 15, 12, 7, 8, 7],
    rollingWindows: [
      { label: "PA 1-100", value: 27.6, target: 34.0 },
      { label: "PA 101-200", value: 29.1, target: 34.0 },
      { label: "PA 201-300", value: 30.4, target: 34.0 },
      { label: "PA 301-400", value: 31.2, target: 34.0 },
      { label: "PA 401-517", value: 31.9, target: 34.0 },
    ],
    prePostSplit: {
      metric: "Sweet-Spot% & Chase% Adaptation",
      pre: "First 250 PA: 28.4% Sweet-Spot% | 29.1% Chase%",
      post: "Final 267 PA (+ALCS G4 HR): 31.5% Sweet-Spot% | 25.6% Chase%",
      status: "xwOBA (.299) lags wOBA (.328); line-drive plane needed",
    },
    milbBridge: [
      { seasonLevel: "2025 Akron AA / Columbus AAA", sample: "348 PA", headlineStat: ".790 AA OPS | .858 AAA OPS", keyNote: "66 BB (.389 MiLB OBP) walk foundation" },
      { seasonLevel: "2026 Columbus Clippers (AAA)", sample: "117 PA (24 G)", headlineStat: ".287/.422/.511 (.933 OPS)", keyNote: "Earned May 2026 MLB promotion" },
      { seasonLevel: "2026 Cleveland Guardians (MLB)", sample: "517 PA (113 G 2B)", headlineStat: ".245/.335/.408 | 110 wRC+ | 2.8 WAR", keyNote: "87.6 mph EV, 30.0% Sweet-Spot%, +1 OAA (53 DP)" },
    ],
    rosterCompliance: {
      serviceTime: "0.842",
      optionsRemaining: 3,
      on40Man: true,
      salary2026: "$780,000",
      arbTimeline: "Pre-Arb 2027-28 | Arb 1 in 2029 | FA 2033",
      complianceNote: "77.5 mph arm (11th pct) anchors him strictly at 2B (+1 OAA, .983 FPCT).",
    },
    coachingPlan: {
      primaryWeakness: "30.0% Sweet-Spot% (12th pct) & .299 xwOBA vs .328 wOBA gap, plus 27.3% two-strike Chase%.",
      biomechIntervention: "Shorten top-rail entry (7.3 -> 7.05 ft swing length) to convert pop-ups/rollovers into 8-32 deg line drives; quick-release 0.68s DP transfer.",
      measurableTarget2027: "Raise Sweet-Spot% from 30.0% to >=34.5%, trim Chase% <=23.5%, and push SB conversion from 76.0% to >=82%.",
    },
  },
};

// ============================================================================
// HISTORICAL SIMILARITY DATABASE (STRICT 2023.5+ HAWK-EYE SENSOR ERA HYGIENE)
// ============================================================================
export interface HistoricalComp {
  id: string;
  name: string;
  season: number; // MLB Hawk-Eye Bat-Tracking launched 2023.5 (2023 All-Star Break)
  team: string;
  role: RoleType;
  kPct: number;
  bbPct: number;
  avgEv: number;
  barrelPct: number;
  hardHitPct: number;
  ffVelo: number | null;
  extension: number | null;
  ivb: number | null;
  batSpeed: number | null; // MUST be null for season < 2023.5
  swingLength: number | null; // MUST be null for season < 2023.5
}

export const HISTORICAL_COMPS: HistoricalComp[] = [
  // Pitchers
  { id: "woo_24", name: "Bryan Woo", season: 2024, team: "SEA", role: "PITCHER", kPct: 21.4, bbPct: 2.8, avgEv: 87.2, barrelPct: 6.2, hardHitPct: 35.1, ffVelo: 95.7, extension: 6.9, ivb: 17.4, batSpeed: null, swingLength: null },
  { id: "ryan_23", name: "Joe Ryan", season: 2023, team: "MIN", role: "PITCHER", kPct: 29.3, bbPct: 5.1, avgEv: 88.4, barrelPct: 8.9, hardHitPct: 38.2, ffVelo: 93.1, extension: 6.8, ivb: 18.1, batSpeed: null, swingLength: null },
  { id: "bibee_24", name: "Tanner Bibee", season: 2024, team: "CLE", role: "PITCHER", kPct: 26.3, bbPct: 6.2, avgEv: 88.1, barrelPct: 7.4, hardHitPct: 36.8, ffVelo: 94.7, extension: 6.7, ivb: 16.9, batSpeed: null, swingLength: null },
  { id: "ober_24", name: "Bailey Ober", season: 2024, team: "MIN", role: "PITCHER", kPct: 26.9, bbPct: 6.1, avgEv: 87.9, barrelPct: 7.8, hardHitPct: 35.9, ffVelo: 91.8, extension: 7.2, ivb: 17.7, batSpeed: null, swingLength: null },
  { id: "whitlock_21", name: "Garrett Whitlock", season: 2021, team: "BOS", role: "PITCHER", kPct: 27.6, bbPct: 5.8, avgEv: 88.1, barrelPct: 5.1, hardHitPct: 36.4, ffVelo: 95.5, extension: 6.8, ivb: 15.8, batSpeed: null, swingLength: null },
  { id: "king_22", name: "Michael King", season: 2022, team: "NYY", role: "PITCHER", kPct: 32.8, bbPct: 7.9, avgEv: 86.9, barrelPct: 4.8, hardHitPct: 33.9, ffVelo: 95.7, extension: 6.7, ivb: 15.6, batSpeed: null, swingLength: null },
  { id: "gaddis_24", name: "Hunter Gaddis", season: 2024, team: "CLE", role: "PITCHER", kPct: 22.8, bbPct: 4.5, avgEv: 87.6, barrelPct: 4.6, hardHitPct: 35.2, ffVelo: 95.7, extension: 6.8, ivb: 16.4, batSpeed: null, swingLength: null },
  { id: "hoffman_24", name: "Jeff Hoffman", season: 2024, team: "PHI", role: "PITCHER", kPct: 33.6, bbPct: 6.0, avgEv: 88.2, barrelPct: 5.9, hardHitPct: 36.9, ffVelo: 96.6, extension: 6.8, ivb: 16.5, batSpeed: null, swingLength: null },
  // Hitters — 2024+ Verified Hawk-Eye Sensor Era
  { id: "tucker_24", name: "Kyle Tucker", season: 2024, team: "HOU", role: "HITTER", kPct: 15.9, bbPct: 16.5, avgEv: 91.6, barrelPct: 10.6, hardHitPct: 46.8, ffVelo: null, extension: null, ivb: null, batSpeed: 71.7, swingLength: 7.3 },
  { id: "kwan_24", name: "Steven Kwan", season: 2024, team: "CLE", role: "HITTER", kPct: 9.4, bbPct: 9.8, avgEv: 86.6, barrelPct: 2.1, hardHitPct: 28.4, ffVelo: null, extension: null, ivb: null, batSpeed: 65.1, swingLength: 6.4 },
  { id: "hoerner_24", name: "Nico Hoerner", season: 2024, team: "CHC", role: "HITTER", kPct: 10.3, bbPct: 6.9, avgEv: 87.1, barrelPct: 2.4, hardHitPct: 31.8, ffVelo: null, extension: null, ivb: null, batSpeed: 68.4, swingLength: 6.9 },
  { id: "turang_24", name: "Brice Turang", season: 2024, team: "MIL", role: "HITTER", kPct: 17.0, bbPct: 8.1, avgEv: 87.3, barrelPct: 3.1, hardHitPct: 33.4, ffVelo: null, extension: null, ivb: null, batSpeed: 68.9, swingLength: 7.1 },
  // Hitters — Pre-2023.5 Legacy Era (Strictly batSpeed: null, swingLength: null)
  { id: "tucker_22", name: "Kyle Tucker (Legacy)", season: 2022, team: "HOU", role: "HITTER", kPct: 14.9, bbPct: 9.2, avgEv: 90.2, barrelPct: 9.8, hardHitPct: 43.9, ffVelo: null, extension: null, ivb: null, batSpeed: null, swingLength: null },
  { id: "brantley_19", name: "Michael Brantley (Legacy)", season: 2019, team: "HOU", role: "HITTER", kPct: 10.4, bbPct: 8.0, avgEv: 90.1, barrelPct: 5.8, hardHitPct: 42.6, ffVelo: null, extension: null, ivb: null, batSpeed: null, swingLength: null },
  { id: "kinsler_12", name: "Ian Kinsler (Legacy)", season: 2012, team: "TEX", role: "HITTER", kPct: 12.3, bbPct: 8.2, avgEv: 88.0, barrelPct: 5.4, hardHitPct: 35.8, ffVelo: null, extension: null, ivb: null, batSpeed: null, swingLength: null },
  { id: "pedroia_11", name: "Dustin Pedroia (Legacy)", season: 2011, team: "BOS", role: "HITTER", kPct: 11.6, bbPct: 11.7, avgEv: 87.8, barrelPct: 4.9, hardHitPct: 35.0, ffVelo: null, extension: null, ivb: null, batSpeed: null, swingLength: null },
];

// ============================================================================
// FAULT INJECTION, AUDIT GATES, SIMPLEX ARSENAL GUARD & QUARANTINE ENGINE
// ============================================================================
export interface FaultFlags {
  inflateObservedUsage20: boolean;
  includeBuntsBug: boolean;
  tamperStoredEv99: boolean;
  corruptZonePlus15: boolean;
  injectAnachronisticBatSpeed: boolean;
  tamperRegistrySig: boolean;
}

export const CLEAN_FAULTS: FaultFlags = Object.freeze({
  inflateObservedUsage20: false,
  includeBuntsBug: false,
  tamperStoredEv99: false,
  corruptZonePlus15: false,
  injectAnachronisticBatSpeed: false,
  tamperRegistrySig: false,
});

export interface AuditCheckResult {
  id: string;
  title: string;
  severity: "CRITICAL" | "WARN";
  status: "PASS" | "WARN" | "FAIL";
  durationMs: number;
  detail: string;
}

export interface PitchUsageInput {
  pitchName: string;
  baselineUsagePct: number;
  proposedUsagePct: number;
  observedRvPer100: number;
}

export interface ArsenalProjectionOutcome {
  status: "VALID" | "BLOCKED_INVALID_SIMPLEX";
  proposedUsageSumPct: number;
  projectedRunDelta: number | null;
  blockingReason: string | null;
}

export function evaluateProposedArsenalMix(
  pitches: PitchUsageInput[],
  totalSeasonPitches: number,
  exposureDecayLambda = 0.035
): ArsenalProjectionOutcome {
  const invalidEntry = pitches.some(
    (p) => !Number.isFinite(p.proposedUsagePct) || p.proposedUsagePct < 0 || p.proposedUsagePct > 100
  );
  const sum = Number(pitches.reduce((acc, p) => acc + p.proposedUsagePct, 0).toFixed(2));
  if (invalidEntry || Math.abs(sum - 100.0) > 0.5) {
    return {
      status: "BLOCKED_INVALID_SIMPLEX",
      proposedUsageSumPct: sum,
      projectedRunDelta: null,
      blockingReason: `Proposed pitch mix sums to ${sum.toFixed(1)}% (must equal 100.0% +- 0.5%). Run-value projections and verified reports are blocked.`,
    };
  }
  let netRvPer100 = 0;
  for (const p of pitches) {
    const deltaPp = p.proposedUsagePct - p.baselineUsagePct;
    const linear = (deltaPp / 100) * p.observedRvPer100;
    const decay = deltaPp > 0 ? (exposureDecayLambda * deltaPp * deltaPp) / 100 : 0;
    netRvPer100 += linear - decay;
  }
  return {
    status: "VALID",
    proposedUsageSumPct: sum,
    projectedRunDelta: Number(((netRvPer100 * totalSeasonPitches) / 100).toFixed(2)),
    blockingReason: null,
  };
}

export function normalizeProposedArsenalToSimplex(pitches: PitchUsageInput[]): PitchUsageInput[] {
  const raw = pitches.reduce((acc, p) => acc + Math.max(0, p.proposedUsagePct), 0);
  if (raw <= 0) return pitches;
  const scaled = pitches.map((p) => ({
    ...p,
    proposedUsagePct: Number(((Math.max(0, p.proposedUsagePct) / raw) * 100).toFixed(1)),
  }));
  const drift = Number((100.0 - scaled.reduce((a, b) => a + b.proposedUsagePct, 0)).toFixed(1));
  if (scaled.length > 0 && Math.abs(drift) > 0) {
    scaled[0].proposedUsagePct = Number((scaled[0].proposedUsagePct + drift).toFixed(1));
  }
  return scaled;
}

export interface CompResult {
  comp: HistoricalComp;
  euclideanDist: number;
  cosineSim: number;
  similarityPct: number;
  usedBatTracking: boolean;
}

export function computeHistoricalSimilarity(
  player: PlayerProfile,
  effectiveAvgEv: number,
  comps: HistoricalComp[],
  eraMode: "SENSOR_2024_PLUS" | "ALL_ERAS_NO_SENSORS"
): CompResult[] {
  const pool = comps.filter(
    (c) => c.role === player.role && (eraMode === "ALL_ERAS_NO_SENSORS" || c.season >= 2023.5)
  );
  const specs: {
    getP: () => number;
    getC: (c: HistoricalComp) => number | null;
    mu: number;
    sd: number;
    w: number;
  }[] =
    player.role === "PITCHER"
      ? [
          { getP: () => player.kPct, getC: (c) => c.kPct, mu: 23.2, sd: 5.2, w: 1.3 },
          { getP: () => player.bbPct, getC: (c) => c.bbPct, mu: 8.1, sd: 2.6, w: 1.2 },
          { getP: () => effectiveAvgEv, getC: (c) => c.avgEv, mu: 88.8, sd: 1.5, w: 1.1 },
          { getP: () => player.ffVelo ?? 94.0, getC: (c) => c.ffVelo, mu: 94.2, sd: 2.1, w: 1.2 },
          { getP: () => player.extension ?? 6.5, getC: (c) => c.extension, mu: 6.45, sd: 0.35, w: 1.0 },
          { getP: () => player.ivb ?? 15.5, getC: (c) => c.ivb, mu: 15.8, sd: 2.2, w: 1.1 },
        ]
      : [
          { getP: () => player.kPct, getC: (c) => c.kPct, mu: 22.4, sd: 5.8, w: 1.2 },
          { getP: () => player.bbPct, getC: (c) => c.bbPct, mu: 8.3, sd: 2.8, w: 1.1 },
          { getP: () => effectiveAvgEv, getC: (c) => c.avgEv, mu: 88.8, sd: 2.1, w: 1.3 },
          { getP: () => player.barrelPct, getC: (c) => c.barrelPct, mu: 7.8, sd: 3.6, w: 1.1 },
          { getP: () => player.hardHitPct, getC: (c) => c.hardHitPct, mu: 39.2, sd: 6.8, w: 1.1 },
          ...(eraMode === "SENSOR_2024_PLUS"
            ? [
                { getP: () => player.batSpeed ?? 71.5, getC: (c: HistoricalComp) => c.batSpeed, mu: 71.5, sd: 2.9, w: 1.25 },
                { getP: () => player.swingLength ?? 7.3, getC: (c: HistoricalComp) => c.swingLength, mu: 7.3, sd: 0.42, w: 1.15 },
              ]
            : []),
        ];

  return pool
    .map((c) => {
      let wSq = 0;
      let wTot = 0;
      let dot = 0;
      let nP = 0;
      let nC = 0;
      for (const s of specs) {
        const cv = s.getC(c);
        if (cv === null) continue;
        const zp = (s.getP() - s.mu) / s.sd;
        const zc = (cv - s.mu) / s.sd;
        wSq += s.w * Math.pow(zp - zc, 2);
        wTot += s.w;
        dot += s.w * zp * zc;
        nP += s.w * zp * zp;
        nC += s.w * zc * zc;
      }
      const d = Math.sqrt(wSq / (wTot || 1));
      const cos = dot / (Math.sqrt(nP * nC) || 1);
      return {
        comp: c,
        euclideanDist: Number(d.toFixed(3)),
        cosineSim: Number(cos.toFixed(3)),
        similarityPct: Number((100 * Math.exp(-0.55 * d)).toFixed(1)),
        usedBatTracking: eraMode === "SENSOR_2024_PLUS" && c.batSpeed !== null,
      };
    })
    .sort((a, b) => b.similarityPct - a.similarityPct);
}

export interface GuardedReport {
  badge: "SNAPSHOT_CHECKS_PASSED" | "QUARANTINED_DO_NOT_DISTRIBUTE";
  allowVerifiedDownload: boolean;
  blockingErrors: string[];
  openDataDifferences: string[];
  dataNotes: string[];
  coachingMarkdown: string;
  executiveMarkdown: string;
}

// Data-check lines for a player's reports. Open differences are stored values still outside tolerance
// against the pitch data. They do not block export, but every report lists them first.
export function profileDataChecks(player: PlayerProfile, audit: typeof PROFILE_AUDIT): { open: string[]; notes: string[] } {
  const a = audit.players[player.id];
  if (!a) {
    return {
      open: [],
      notes: [
        player.role === "PITCHER"
          ? `${player.name}'s stored pitching values have not been checked against pitch-level data.`
          : `${player.name}'s hitting values have not been checked against pitch-level data. The 3.3.1 audit covers the two pitchers only.`,
      ],
    };
  }
  const names: Record<string, string> = {
    usage: "usage", usage_vs_l: "usage vs LHB", usage_vs_r: "usage vs RHB", velo: "velocity", ivb: "IVB", hb: "HB", rv100: "RV/100",
    whiff: "whiff rate", whiffPct: "season whiff rate", chasePct: "season chase rate", gbPct: "ground-ball rate", ffVelo: "four-seam velocity", extension: "extension",
  };
  const label = (r: (typeof a.rows)[number]) => `${r.pitch ? r.pitch + " " : ""}${names[r.field] ?? r.field}`;
  const open = a.rows.filter((r) => r.open).map((r) => `${label(r)}: stored ${r.current}, pitch data ${r.observed} (tolerance ${r.tolerance})`);
  const small = a.rows.filter((r) => r.corrected !== null && r.small_sample).map((r) => label(r));
  const notes = [
    `${a.checked} stored values checked against ${player.name}'s 2026 Statcast pitches. ${a.corrected} corrected in 3.3.1 (${a.outside} had been outside tolerance). ${open.length ? open.length + " still open." : "None open."}`,
    ...(small.length ? [`Small samples behind corrected values: ${small.join(", ")}.`] : []),
    `Not checked: ${audit.fields_not_checked.join("; ")}.`,
  ];
  return { open, notes };
}

export interface DerivedPlayerAnalytics {
  player: PlayerProfile;
  effectiveAvgEv: number;
  observedCanonicalFip: number | null;
  regressedRates: RateProfile | null;
  regressedCanonicalFip: number | null;
  reliabilities: {
    kPct: number;
    bbPct: number;
    avgEv: number;
    kinematicOrBarrel: number;
  };
  evCi90: [number, number];
  kCi90: [number, number];
  bbCi90: [number, number];
  auditChecks: AuditCheckResult[];
  hasCriticalAuditFailure: boolean;
  arsenalOutcome: ArsenalProjectionOutcome;
  roleProjection: RoleProjectionOutput | null;
  topComps: CompResult[];
  report: GuardedReport;
}

export function derivePlayerAnalytics(params: {
  player: PlayerProfile;
  faults: FaultFlags;
  proposedPitches: PitchUsageInput[];
  targetPitchesPerApp: number;
  eraMode: "SENSOR_2024_PLUS" | "ALL_ERAS_NO_SENSORS";
  exposureDecayLambda: number;
  benchmark: ConversionBenchmarkAudit;
  profileAudit?: typeof PROFILE_AUDIT;
}): DerivedPlayerAnalytics {
  const { player, faults, proposedPitches, targetPitchesPerApp, eraMode, exposureDecayLambda, benchmark } = params;
  const dataChecks = profileDataChecks(player, params.profileAudit ?? PROFILE_AUDIT);
  const now = () => (typeof performance !== "undefined" ? performance.now() : Date.now());

  // Effective EV under fault switches
  const rawBuntIncludedEv =
    player.buntBbe > 0
      ? Number(
          (
            (player.compBbe * player.storedCompEv + player.buntBbe * player.buntAvgEv) /
            (player.compBbe + player.buntBbe)
          ).toFixed(1)
        )
      : player.storedCompEv;
  const effectiveAvgEv = faults.tamperStoredEv99
    ? 99.9
    : faults.includeBuntsBug
    ? rawBuntIncludedEv
    : player.storedCompEv;

  // --- 6 EXECUTABLE AUDIT GATES ---
  const auditChecks: AuditCheckResult[] = [];

  // G1: Local snapshot checksum
  const t1 = now();
  const liveAnchor = buildCanonicalRegistryAnchor(SAVANT_REFERENCE_REGISTRY, faults.tamperRegistrySig);
  const liveFnv = fnv1a32Hex(liveAnchor);
  const sigOk = liveFnv === EXPECTED_REGISTRY_FNV1A32;
  auditChecks.push({
    id: "G1_REGISTRY_CHECKSUM",
    title: "Local registry checksum",
    severity: "CRITICAL",
    status: sigOk ? "PASS" : "FAIL",
    durationMs: Number(Math.max(0.02, now() - t1).toFixed(3)),
    detail: sigOk
      ? `FNV1a-32 ${liveFnv} matches the bundled snapshot (SHA-256 ${EXPECTED_REGISTRY_SHA256.slice(0, 12)}...).`
      : `Registry digest mismatch: observed ${liveFnv} vs expected ${EXPECTED_REGISTRY_FNV1A32}.`,
  });

  // G2: 2026 snapshot checks
  const t2 = now();
  const ref = SAVANT_REFERENCE_REGISTRY[player.id];
  const mismatches: string[] = [];
  if (player.mlbamId !== ref.mlbamId || player.role !== ref.role) mismatches.push("Player ID or role mismatch");
  for (const key of ["paOrTbf", "compBbe", "buntBbe"] as const) {
    if (player[key] !== ref[key]) mismatches.push(key + " differs from the snapshot");
  }
  if (![effectiveAvgEv, player.kPct, player.bbPct].every(Number.isFinite)) mismatches.push("Missing or invalid rate");
  if (player.role === "PITCHER") {
    const c = player.pitchingCounts;
    if (!c || c.outs <= 0 || !Object.values(c).every(v => Number.isInteger(v) && v >= 0) ||
        Math.abs(100 * c.so / player.paOrTbf - player.kPct) > 0.05 ||
        Math.abs(100 * c.bb / player.paOrTbf - player.bbPct) > 0.05 ||
        Number(((13*c.hr + 3*(c.bb+c.hbp) - 2*c.so) * 3 / c.outs + 3.102).toFixed(2)) !== ref.canonicalFip) {
      mismatches.push("Pitcher event totals and snapshot disagree");
    }
  }
  if (Math.abs(effectiveAvgEv - ref.avgEvComp) > 0.05) {
    mismatches.push(`Avg EV ${effectiveAvgEv.toFixed(1)} != Savant ${ref.avgEvComp.toFixed(1)} mph`);
  }
  if (Math.abs(player.kPct - ref.kPct) > 0.05) mismatches.push(`K% ${player.kPct} != ${ref.kPct}%`);
  if (Math.abs(player.bbPct - ref.bbPct) > 0.05) mismatches.push(`BB% ${player.bbPct} != ${ref.bbPct}%`);
  if (player.pitches !== ref.pitches) mismatches.push(`Pitches ${player.pitches} != ${ref.pitches}`);
  auditChecks.push({
    id: "G2_OFFICIAL_SAVANT_RECONCILIATION",
    title: "Player and 2026 snapshot consistency",
    severity: "CRITICAL",
    status: mismatches.length === 0 ? "PASS" : "FAIL",
    durationMs: Number(Math.max(0.02, now() - t2).toFixed(3)),
    detail:
      mismatches.length === 0
        ? `Reconciled against MLBAM #${ref.mlbamId}: EV ${effectiveAvgEv.toFixed(1)} mph (${ref.compBbe} comp BBE, ${ref.buntBbe} bunts excluded), K% ${ref.kPct}%, BB% ${ref.bbPct}%, ${ref.pitches} pitches.`
        : `Snapshot discrepancy: ${mismatches.join("; ")}.`,
  });

  // G3: Observed Arsenal Usage Simplex
  const t3 = now();
  const obsArsenalSum = Number(
    player.arsenal
      .reduce((acc, p, idx) => acc + p.usage + (faults.inflateObservedUsage20 && idx === 0 ? 20 : 0), 0)
      .toFixed(1)
  );
  const obsUsageOk = Math.abs(obsArsenalSum - 100.0) <= 0.5 && player.arsenal.every(p => Number.isFinite(p.usage) && p.usage >= 0 && p.usage <= 100);
  auditChecks.push({
    id: "G3_OBSERVED_ARSENAL_SIMPLEX",
    title: "Observed Pitch Usage Conservation (100.0% +- 0.5%)",
    severity: "CRITICAL",
    status: obsUsageOk ? "PASS" : "FAIL",
    durationMs: Number(Math.max(0.01, now() - t3).toFixed(3)),
    detail: obsUsageOk
      ? `Observed pitch distribution sums to ${obsArsenalSum.toFixed(1)}%.`
      : `Invalid observed pitch usage sum: ${obsArsenalSum.toFixed(1)}% (delta ${(obsArsenalSum - 100).toFixed(1)} pp).`,
  });

  // G4: Swing-Take Zone Partition
  const t4 = now();
  const zoneSum = Number(
    (
      player.zones.heart +
      player.zones.shadow +
      player.zones.chase +
      player.zones.waste +
      (faults.corruptZonePlus15 ? 15 : 0)
    ).toFixed(1)
  );
  const zoneOk = Math.abs(zoneSum - 100.0) <= 0.5 && [player.zones.heart, player.zones.shadow, player.zones.chase, player.zones.waste].every(v => v >= 0 && v <= 100);
  auditChecks.push({
    id: "G4_SWING_TAKE_ZONE_PARTITION",
    title: "Statcast Concentric Zone Partition",
    severity: "CRITICAL",
    status: zoneOk ? "PASS" : "FAIL",
    durationMs: Number(Math.max(0.01, now() - t4).toFixed(3)),
    detail: zoneOk
      ? `Heart + Shadow + Chase + Waste = ${zoneSum.toFixed(1)}%.`
      : `Corrupted zone partition sum ${zoneSum.toFixed(1)}% (expected 100.0% +- 0.5%).`,
  });

  // G5: Historical Hawk-Eye Bat-Tracking Sensor Era Hygiene
  const t5 = now();
  const mutatedComps = HISTORICAL_COMPS.map((c) =>
    faults.injectAnachronisticBatSpeed && c.id === "kinsler_12" ? { ...c, batSpeed: 72.1 } : c
  );
  const anachronisms = mutatedComps.filter(
    (c) => c.season < 2023.5 && (c.batSpeed !== null || c.swingLength !== null)
  );
  auditChecks.push({
    id: "G5_HISTORICAL_SENSOR_ERA_INTEGRITY",
    title: "Hawk-Eye Bat-Tracking Era Cutoff (>= 2023.5)",
    severity: "CRITICAL",
    status: anachronisms.length === 0 ? "PASS" : "FAIL",
    durationMs: Number(Math.max(0.01, now() - t5).toFixed(3)),
    detail:
      anachronisms.length === 0
        ? "All pre-2023.5 comps enforce batSpeed = null & swingLength = null."
        : `Anachronistic sensor data detected on pre-2023.5 comp(s): ${anachronisms.map((a) => `${a.season} ${a.name}`).join(", ")}.`,
  });

  // G6: Metric-Specific Stabilization & Sample Warning Gate
  const t6 = now();
  const rK = player.paOrTbf / (player.paOrTbf + STABILIZATION_K.kPct.k);
  const rBb = player.paOrTbf / (player.paOrTbf + STABILIZATION_K.bbPct.k);
  const rEv = player.compBbe / (player.compBbe + STABILIZATION_K.avgEv.k);
  const rKinOrBrl =
    player.role === "PITCHER"
      ? player.pitches / (player.pitches + STABILIZATION_K.extensionIvb.k)
      : player.compBbe / (player.compBbe + STABILIZATION_K.barrelPct.k);
  const minRel = Math.min(rK, rBb, rEv);
  auditChecks.push({
    id: "G6_METRIC_SPECIFIC_STABILIZATION",
    title: "Metric-Specific Stabilization & Sample Gate",
    severity: "WARN",
    status: minRel >= 0.7 ? "PASS" : "WARN",
    durationMs: Number(Math.max(0.01, now() - t6).toFixed(3)),
    detail:
      minRel >= 0.7
        ? `All primary stabilization weights >= 0.70 (r_K=${rK.toFixed(2)}, r_BB=${rBb.toFixed(2)}, r_EV=${rEv.toFixed(2)}, r_Ext/Brl=${rKinOrBrl.toFixed(2)}).`
        : `Small-sample shrinkage active: r_BB=${rBb.toFixed(2)} (${player.paOrTbf} TBF vs k=170); Empirical Bayes priors & wide 90% CIs applied.`,
  });

  const hasCriticalAuditFailure = auditChecks.some(
    (c) => c.severity === "CRITICAL" && c.status === "FAIL"
  );

  // Metric-specific 90% confidence intervals (+- 1.645 * SE)
  const evSe = 6.4 / Math.sqrt(Math.max(1, player.compBbe));
  const kSe = Math.sqrt((player.kPct * (100 - player.kPct)) / Math.max(1, player.paOrTbf));
  const bbSe = Math.sqrt((player.bbPct * (100 - player.bbPct)) / Math.max(1, player.paOrTbf));
  const evCi90: [number, number] = [
    Number((effectiveAvgEv - 1.645 * evSe).toFixed(1)),
    Number((effectiveAvgEv + 1.645 * evSe).toFixed(1)),
  ];
  const kCi90: [number, number] = [
    Number(Math.max(0, player.kPct - 1.645 * kSe).toFixed(1)),
    Number((player.kPct + 1.645 * kSe).toFixed(1)),
  ];
  const bbCi90: [number, number] = [
    Number(Math.max(0, player.bbPct - 1.645 * bbSe).toFixed(1)),
    Number((player.bbPct + 1.645 * bbSe).toFixed(1)),
  ];

  // Unified Canonical FIP & Role Conversion
  let observedCanonicalFip: number | null = null;
  let regressedRates: RateProfile | null = null;
  let regressedCanonicalFip: number | null = null;
  let roleProjection: RoleProjectionOutput | null = null;

  if (player.role === "PITCHER") {
    // Derive rates from integer events. Round only the displayed FIP.
    const counts = player.pitchingCounts;
    const pct = (count: number) => 100 * count / player.paOrTbf;
    const obsRates: RateProfile = {
      kPct: counts ? pct(counts.so) : player.kPct,
      bbPct: counts ? pct(counts.bb) : player.bbPct,
      hbpPct: counts ? pct(counts.hbp) : player.hbpPct,
      hrPerBfPct: counts ? pct(counts.hr) : player.hrPerBfPct,
      bfPerIp: counts ? player.paOrTbf * 3 / counts.outs : player.bfPerIp,
      cFip: 3.102,
    };
    observedCanonicalFip = Number(computeCanonicalFipFromRates(obsRates).toFixed(2));
    const rHr = player.paOrTbf / (player.paOrTbf + STABILIZATION_K.hrPerBfPct.k);
    const lgK = player.pitchesPerApp && player.pitchesPerApp < 35 ? 24.8 : 22.6;
    const lgBb = player.pitchesPerApp && player.pitchesPerApp < 35 ? 8.8 : 8.0;
    const lgHr = 2.95;
    regressedRates = {
      kPct: Number((rK * obsRates.kPct + (1 - rK) * lgK).toFixed(2)),
      bbPct: Number((rBb * obsRates.bbPct + (1 - rBb) * lgBb).toFixed(2)),
      hbpPct: obsRates.hbpPct,
      hrPerBfPct: Number((rHr * obsRates.hrPerBfPct + (1 - rHr) * lgHr).toFixed(3)),
      bfPerIp: obsRates.bfPerIp,
      cFip: 3.102,
    };
    regressedCanonicalFip = Number(computeCanonicalFipFromRates(regressedRates).toFixed(2));
    roleProjection = projectPitcherWorkloadConversion(
      regressedRates,
      player.ffVelo ?? 95.0,
      player.pitchesPerApp ?? 85.0,
      targetPitchesPerApp,
      benchmark
    );
  }

  const arsenalOutcome = evaluateProposedArsenalMix(
    proposedPitches,
    player.pitches,
    exposureDecayLambda
  );
  const topComps = computeHistoricalSimilarity(player, effectiveAvgEv, mutatedComps, eraMode);

  // HARD QUARANTINE EXPORT GATE
  const blockingErrors = auditChecks
    .filter((c) => c.severity === "CRITICAL" && c.status === "FAIL")
    .map((c) => `[${c.id}] ${c.detail}`);
  if (arsenalOutcome.status !== "VALID" && arsenalOutcome.blockingReason) {
    blockingErrors.push(`[ARSENAL_SIMPLEX_BLOCK] ${arsenalOutcome.blockingReason}`);
  }

  let report: GuardedReport;
  if (blockingErrors.length > 0) {
    const qText = [
      `# QUARANTINED DRAFT — VALIDATION FAILURE (${player.name})`,
      `**STATUS:** UNVERIFIED / BLOCKED FROM COACHING & FRONT-OFFICE DISTRIBUTION`,
      `Recommendations and projections are withheld due to ${blockingErrors.length} critical integrity violation(s):`,
      ...blockingErrors.map((e) => `- ${e}`),
      ...(dataChecks.open.length ? [`Open data differences (${dataChecks.open.length}):`, ...dataChecks.open.map((x) => `- ${x}`)] : []),
      `
Reset fault injections and normalize proposed pitch usage to 100.0% before exporting.`,
    ].join("\n");
    report = {
      badge: "QUARANTINED_DO_NOT_DISTRIBUTE",
      allowVerifiedDownload: false,
      blockingErrors,
      openDataDifferences: dataChecks.open,
      dataNotes: dataChecks.notes,
      coachingMarkdown: qText,
      executiveMarkdown: qText,
    };
  } else {
    const topComp = topComps[0];
    const headlinePerf =
      player.role === "PITCHER"
        ? `Observed 2026 Canonical FIP: ${observedCanonicalFip?.toFixed(2)} | Regressed Baseline FIP: ${regressedCanonicalFip?.toFixed(2)} | Role-Target (${targetPitchesPerApp.toFixed(0)} P/App) FIP: ${roleProjection?.projectedCanonicalFip.toFixed(2)} (illustrative range ${roleProjection?.fipCi90[0].toFixed(2)}-${roleProjection?.fipCi90[1].toFixed(2)})`
        : `Observed 2026 Slash: ${player.slashLine} | ${player.wrcPlus} wRC+ | ${player.fWar.toFixed(1)} fWAR | Bat Speed: ${player.batSpeed} mph | Swing Length: ${player.swingLength} ft`;
    const scopeNote = "Portfolio exercise using a static snapshot. The conversion model uses a selected sample. Its projections are exploratory.";
    const dataBlock = [
      ...(dataChecks.open.length
        ? [`## DATA DIFFERENCES OPEN (${dataChecks.open.length})`, ...dataChecks.open.map((x) => `- ${x}`), `Resolve these before relying on the figures below.`]
        : []),
      `**Data checks:** ${dataChecks.notes.join(" ")}`,
    ];
    const coachingMarkdown = [
      `# DRAFT 2027 INDIVIDUAL DEVELOPMENT PLAN — ${player.name} (${player.team} ${player.position})`,
      scopeNote,
      ...dataBlock,
      `**Internal checks:** SNAPSHOT_CHECKS_PASSED (MLBAM #${player.mlbamId} | Registry Digest ${EXPECTED_REGISTRY_FNV1A32})`,
      `**2026 Anchor Baseline:** ${player.paOrTbf} TBF/PA | ${player.pitches} Pitches | K% ${player.kPct.toFixed(1)}% (90% CI ${kCi90[0]}-${kCi90[1]}%) | BB% ${player.bbPct.toFixed(1)}% (90% CI ${bbCi90[0]}-${bbCi90[1]}%) | Competitive Avg EV ${effectiveAvgEv.toFixed(1)} mph (90% CI ${evCi90[0]}-${evCi90[1]} mph)`,
      `**Performance Model:** ${headlinePerf}`,
      `**Proposed Mix / Exposure Delta:** ${arsenalOutcome.projectedRunDelta !== null ? `${arsenalOutcome.projectedRunDelta >= 0 ? "+" : ""}${arsenalOutcome.projectedRunDelta.toFixed(2)} projected runs` : "N/A"} (Simplex ${arsenalOutcome.proposedUsageSumPct.toFixed(1)}%)`,
      `**Top Historical Comp:** ${topComp ? `${topComp.comp.season} ${topComp.comp.name} (${topComp.similarityPct.toFixed(1)}% similarity, Cosine ${topComp.cosineSim})` : "None"}`,
      `## 1. Identified Opportunity [OBSERVED_2026]`,
      `- ${player.coachingPlan.primaryWeakness}`,
      `## 2. Mechanical & Tactical Prescription [EXPERIMENTAL_COACHING_PRIOR]`,
      `- ${player.coachingPlan.biomechIntervention}`,
      `## 3. 2027 Measurable KPI Target`,
      `- ${player.coachingPlan.measurableTarget2027}`,
    ].join("\n");

    const executiveMarkdown = [
      `# DRAFT FRONT-OFFICE MEMORANDUM — ${player.name} (${player.team})`,
      scopeNote,
      ...dataBlock,
      `**Audit Clearance:** SNAPSHOT_CHECKS_PASSED | Digest ${EXPECTED_REGISTRY_FNV1A32} | Internal checks only`,
      `**Roster & Contractual Posture:** Service Time ${player.rosterCompliance.serviceTime} | Options: ${player.rosterCompliance.optionsRemaining} | 2026 Salary: ${player.rosterCompliance.salary2026} | ${player.rosterCompliance.arbTimeline}`,
      `**Quantitative Valuation:** ${headlinePerf}`,
      `**Competitive BBE Exit Velocity:** ${effectiveAvgEv.toFixed(1)} mph across ${player.compBbe} competitive BBE (${player.buntBbe} bunts excluded per Statcast Audit Rule #04).`,
      `**Closest Historical Benchmark:** ${topComp ? `${topComp.comp.season} ${topComp.comp.name} (${topComp.similarityPct.toFixed(1)}%)` : "N/A"}`,
      `**Roster & Deployment Recommendation:** ${player.rosterCompliance.complianceNote}`,
    ].join("\n");

    report = {
      badge: "SNAPSHOT_CHECKS_PASSED",
      allowVerifiedDownload: true,
      blockingErrors: [],
      openDataDifferences: dataChecks.open,
      dataNotes: dataChecks.notes,
      coachingMarkdown,
      executiveMarkdown,
    };
  }

  return {
    player,
    effectiveAvgEv,
    observedCanonicalFip,
    regressedRates,
    regressedCanonicalFip,
    reliabilities: {
      kPct: Number(rK.toFixed(3)),
      bbPct: Number(rBb.toFixed(3)),
      avgEv: Number(rEv.toFixed(3)),
      kinematicOrBarrel: Number(rKinOrBrl.toFixed(3)),
    },
    evCi90,
    kCi90,
    bbCi90,
    auditChecks,
    hasCriticalAuditFailure,
    arsenalOutcome,
    roleProjection,
    topComps,
    report,
  };
}

// ============================================================================
// 54-CASE AUTOMATED REGRESSION TEST SUITE (6 FAMILIES: 16+10+8+8+6+6 = 54)
// ============================================================================
export interface RegressionTestResult {
  id: string;
  family: string;
  name: string;
  passed: boolean;
  actual: string;
}

export function runRegressionSuite54(
  cohort: TransitionRecord[],
  benchmark: ConversionBenchmarkAudit
): RegressionTestResult[] {
  const results: RegressionTestResult[] = [];
  const push = (id: string, family: string, name: string, passed: boolean, actual: string) =>
    results.push({ id, family, name, passed, actual });

  const defaultMix = (p: PlayerProfile): PitchUsageInput[] =>
    p.arsenal.map((a) => ({
      pitchName: a.name,
      baselineUsagePct: a.usage,
      proposedUsagePct: a.usage,
      observedRvPer100: a.rv100,
    }));

  // FAMILY 1 (16 tests): 2026 snapshot consistency (4 players x 4 anchor metrics)
  const expectedAnchors: Record<string, [number, number, number, number]> = {
    scott: [28.3, 9.9, 1964, 86.8],
    slaten: [28.5, 5.8, 508, 88.3],
    delauter: [14.7, 10.7, 2144, 91.4],
    bazzana: [20.7, 10.8, 2085, 87.6],
  };
  let f1Idx = 1;
  for (const pid of ["scott", "slaten", "delauter", "bazzana"]) {
    const p = PLAYERS_2026[pid];
    const [ek, ebb, epit, eev] = expectedAnchors[pid];
    push(`F1-${f1Idx++}`, "F1: 2026 Source Parity", `${p.name} K% == ${ek}%`, Math.abs(p.kPct - ek) < 0.01, `${p.kPct}%`);
    push(`F1-${f1Idx++}`, "F1: 2026 Source Parity", `${p.name} BB% == ${ebb}%`, Math.abs(p.bbPct - ebb) < 0.01, `${p.bbPct}%`);
    push(`F1-${f1Idx++}`, "F1: 2026 Source Parity", `${p.name} Pitches == ${epit}`, p.pitches === epit, `${p.pitches}`);
    push(`F1-${f1Idx++}`, "F1: 2026 Source Parity", `${p.name} Avg EV == ${eev} mph`, Math.abs(p.storedCompEv - eev) < 0.01, `${p.storedCompEv} mph`);
  }

  // FAMILY 2 (10 tests): Quarantine Export Blocking (5 faults x 2 report checks)
  const faultCases: [string, Partial<FaultFlags>][] = [
    ["Tampered 99.9 EV", { tamperStoredEv99: true }],
    ["Bunts included", { includeBuntsBug: true }],
    ["120% Observed Usage", { inflateObservedUsage20: true }],
    ["115% Zone Partition", { corruptZonePlus15: true }],
    ["Mismatched registry checksum", { tamperRegistrySig: true }],
  ];
  let f2Idx = 1;
  for (const [label, fPatch] of faultCases) {
    const d = derivePlayerAnalytics({
      player: PLAYERS_2026.scott,
      faults: { ...CLEAN_FAULTS, ...fPatch },
      proposedPitches: defaultMix(PLAYERS_2026.scott),
      targetPitchesPerApp: 85.4,
      eraMode: "SENSOR_2024_PLUS",
      exposureDecayLambda: 0.035,
      benchmark,
    });
    push(
      `F2-${f2Idx++}`,
      "F2: Quarantine Gate",
      `${label} locks verified download`,
      d.report.allowVerifiedDownload === false && d.report.badge === "QUARANTINED_DO_NOT_DISTRIBUTE",
      `allow=${d.report.allowVerifiedDownload}`
    );
    push(
      `F2-${f2Idx++}`,
      "F2: Quarantine Gate",
      `${label} strips clearance claim from Exec Memo`,
      !d.report.executiveMarkdown.includes("SNAPSHOT_CHECKS_PASSED") &&
        d.report.executiveMarkdown.includes("QUARANTINED DRAFT"),
      d.report.badge
    );
  }

  // FAMILY 3 (8 tests): Proposed Simplex Pitch-Mix Guard
  const scottMix120 = defaultMix(PLAYERS_2026.scott).map((m, i) =>
    i === 0 ? { ...m, proposedUsagePct: m.proposedUsagePct + 20 } : m
  );
  const out120 = evaluateProposedArsenalMix(scottMix120, 1964);
  push("F3-1", "F3: Simplex Guard", "120% proposed mix returns BLOCKED_INVALID_SIMPLEX", out120.status === "BLOCKED_INVALID_SIMPLEX", out120.status);
  push("F3-2", "F3: Simplex Guard", "120% proposed mix forces projectedRunDelta === null", out120.projectedRunDelta === null, `${out120.projectedRunDelta}`);
  const dSimplexFail = derivePlayerAnalytics({
    player: PLAYERS_2026.scott,
    faults: CLEAN_FAULTS,
    proposedPitches: scottMix120,
    targetPitchesPerApp: 85.4,
    eraMode: "SENSOR_2024_PLUS",
    exposureDecayLambda: 0.035,
    benchmark,
  });
  push("F3-3", "F3: Simplex Guard", "120% proposed mix quarantines Executive Memo", !dSimplexFail.report.allowVerifiedDownload, `allow=${dSimplexFail.report.allowVerifiedDownload}`);
  const out85 = evaluateProposedArsenalMix(
    defaultMix(PLAYERS_2026.scott).map((m, i) => (i === 0 ? { ...m, proposedUsagePct: m.proposedUsagePct - 15 } : m)),
    1964
  );
  push("F3-4", "F3: Simplex Guard", "85% under-allocated mix blocked", out85.projectedRunDelta === null, out85.status);
  const outNeg = evaluateProposedArsenalMix(
    defaultMix(PLAYERS_2026.scott).map((m, i) => (i === 5 ? { ...m, proposedUsagePct: -2 } : i === 0 ? { ...m, proposedUsagePct: m.proposedUsagePct + 2 } : m)),
    1964
  );
  push("F3-5", "F3: Simplex Guard", "Negative pitch share (-2%) blocked even at 100% sum", outNeg.projectedRunDelta === null, outNeg.status);
  const normMix = normalizeProposedArsenalToSimplex(scottMix120);
  const outNorm = evaluateProposedArsenalMix(normMix, 1964);
  push("F3-6", "F3: Simplex Guard", "normalizeProposedArsenalToSimplex restores 100.0% sum", Math.abs(outNorm.proposedUsageSumPct - 100) <= 0.1 && outNorm.status === "VALID", `${outNorm.proposedUsageSumPct}%`);
  // Move the curveball and split-change down to 1.6% each and give the difference to the cutter.
  // (3.3.1: written relative to the stored mix, which the profile audit corrected.)
  const scottBase = defaultMix(PLAYERS_2026.scott);
  const shareOf = (name: string) => scottBase.find((m) => m.pitchName === name)?.proposedUsagePct ?? 0;
  const freed = shareOf("Curveball") - 1.6 + (shareOf("Split-Change") - 1.6);
  const scottOpt = scottBase.map((m) =>
    m.pitchName === "Cutter"
      ? { ...m, proposedUsagePct: Math.round((m.proposedUsagePct + freed) * 10) / 10 }
      : m.pitchName === "Curveball" || m.pitchName === "Split-Change"
      ? { ...m, proposedUsagePct: 1.6 }
      : m
  );
  const outOpt = evaluateProposedArsenalMix(scottOpt, 1964);
  push("F3-7", "F3: Simplex Guard", "Valid Cutter reallocation yields positive run delta", outOpt.status === "VALID" && (outOpt.projectedRunDelta ?? 0) > 0, `${outOpt.projectedRunDelta} runs`);
  const outHiDecay = evaluateProposedArsenalMix(scottOpt, 1964, 0.08);
  push("F3-8", "F3: Simplex Guard", "Higher exposure penalty lambda reduces marginal RV gain", (outHiDecay.projectedRunDelta ?? 0) < (outOpt.projectedRunDelta ?? 0), `${outHiDecay.projectedRunDelta} < ${outOpt.projectedRunDelta}`);

  // FAMILY 4 (8 tests): Unified Canonical FIP & 60-Pitcher LOOCV Benchmark
  const dScott = derivePlayerAnalytics({
    player: PLAYERS_2026.scott,
    faults: CLEAN_FAULTS,
    proposedPitches: defaultMix(PLAYERS_2026.scott),
    targetPitchesPerApp: 85.4,
    eraMode: "SENSOR_2024_PLUS",
    exposureDecayLambda: 0.035,
    benchmark,
  });
  const dSlaten = derivePlayerAnalytics({
    player: PLAYERS_2026.slaten,
    faults: CLEAN_FAULTS,
    proposedPitches: defaultMix(PLAYERS_2026.slaten),
    targetPitchesPerApp: 14.1,
    eraMode: "SENSOR_2024_PLUS",
    exposureDecayLambda: 0.035,
    benchmark,
  });
  push("F4-1", "F4: Canonical FIP & LOOCV", "Cohort size meets N >= 50 requirement (N=60)", cohort.length === 60 && benchmark.cohortMinimumMet, `N=${cohort.length}`);
  push("F4-2", "F4: Canonical FIP & LOOCV", "Scott observed canonical FIP == 3.61", dScott.observedCanonicalFip === 3.61, `${dScott.observedCanonicalFip}`);
  push("F4-3", "F4: Canonical FIP & LOOCV", "Slaten observed canonical FIP == 3.04", dSlaten.observedCanonicalFip === 3.04, `${dSlaten.observedCanonicalFip}`);
  push("F4-4", "F4: Canonical FIP & LOOCV", "Zero-workload shift matches regressed canonical FIP identically", dScott.roleProjection?.projectedCanonicalFip === dScott.regressedCanonicalFip, `${dScott.roleProjection?.projectedCanonicalFip} == ${dScott.regressedCanonicalFip}`);
  push("F4-5", "F4: Canonical FIP & LOOCV", "Ridge LOOCV RMSE strictly beats Historical Mean Shift", benchmark.rmseRidgeRegression < benchmark.rmseHistoricalMeanShift, `${benchmark.rmseRidgeRegression} < ${benchmark.rmseHistoricalMeanShift}`);
  push("F4-6", "F4: Canonical FIP & LOOCV", "Ridge LOOCV RMSE <= Unregularized OLS RMSE", benchmark.rmseRidgeRegression <= benchmark.rmseUnregularizedOls, `${benchmark.rmseRidgeRegression} <= ${benchmark.rmseUnregularizedOls}`);
  push("F4-7", "F4: Canonical FIP & LOOCV", "Historical Mean Shift beats Zero-Change Starter FIP", benchmark.rmseHistoricalMeanShift < benchmark.rmseZeroChange, `${benchmark.rmseHistoricalMeanShift} < ${benchmark.rmseZeroChange}`);
  const dScottRel = derivePlayerAnalytics({
    player: PLAYERS_2026.scott,
    faults: CLEAN_FAULTS,
    proposedPitches: defaultMix(PLAYERS_2026.scott),
    targetPitchesPerApp: 17.0,
    eraMode: "SENSOR_2024_PLUS",
    exposureDecayLambda: 0.035,
    benchmark,
  });
  push("F4-8", "F4: Canonical FIP & LOOCV", "Scott 1-IP relief conversion lowers FIP & boosts velo", (dScottRel.roleProjection?.projectedCanonicalFip ?? 9) < (dScott.regressedCanonicalFip ?? 0) && (dScottRel.roleProjection?.projectedVelo ?? 0) > 95.4, `FIP ${dScottRel.roleProjection?.projectedCanonicalFip}, Velo ${dScottRel.roleProjection?.projectedVelo}`);

  // FAMILY 5 (6 tests): Sensor-Era Hygiene & Metric-Specific Stabilization
  const pre23 = HISTORICAL_COMPS.filter((c) => c.season < 2023.5);
  push("F5-1", "F5: Era & Stabilization", "All pre-2023.5 historical comps have batSpeed === null", pre23.length >= 4 && pre23.every((c) => c.batSpeed === null && c.swingLength === null), `${pre23.length} legacy comps clean`);
  const dEraFault = derivePlayerAnalytics({
    player: PLAYERS_2026.bazzana,
    faults: { ...CLEAN_FAULTS, injectAnachronisticBatSpeed: true },
    proposedPitches: defaultMix(PLAYERS_2026.bazzana),
    targetPitchesPerApp: 18,
    eraMode: "ALL_ERAS_NO_SENSORS",
    exposureDecayLambda: 0.035,
    benchmark,
  });
  push("F5-2", "F5: Era & Stabilization", "Injected 2012 Kinsler batSpeed fails G5 & quarantines", dEraFault.hasCriticalAuditFailure && !dEraFault.report.allowVerifiedDownload, "G5 FAIL");
  push("F5-3", "F5: Era & Stabilization", "Sensor-2024+ mode excludes pre-2023.5 hitters", computeHistoricalSimilarity(PLAYERS_2026.delauter, 91.4, HISTORICAL_COMPS, "SENSOR_2024_PLUS").every((r) => r.comp.season >= 2024), "2024+ only");
  push("F5-4", "F5: Era & Stabilization", "Extension/iVB uses k=20 pitches (distinct from EV k=60 BBE)", STABILIZATION_K.extensionIvb.k === 20 && STABILIZATION_K.avgEv.k === 60 && dScott.reliabilities.kinematicOrBarrel > dScott.reliabilities.avgEv, `r_ext=${dScott.reliabilities.kinematicOrBarrel} > r_ev=${dScott.reliabilities.avgEv}`);
  push("F5-5", "F5: Era & Stabilization", "Slaten 137 TBF triggers G6 small-sample BB% warning", dSlaten.auditChecks.find((c) => c.id === "G6_METRIC_SPECIFIC_STABILIZATION")?.status === "WARN", `r_BB=${dSlaten.reliabilities.bbPct}`);
  push("F5-6", "F5: Era & Stabilization", "Slaten 90% EV CI wider than Scott 90% EV CI (90 vs 284 BBE)", dSlaten.evCi90[1] - dSlaten.evCi90[0] > dScott.evCi90[1] - dScott.evCi90[0], `${(dSlaten.evCi90[1] - dSlaten.evCi90[0]).toFixed(1)} > ${(dScott.evCi90[1] - dScott.evCi90[0]).toFixed(1)}`);

  // FAMILY 6 (6 tests): Cross-Setting Dynamic Report Synchronization
  let f6Idx = 1;
  for (const pid of ["scott", "slaten", "delauter", "bazzana"]) {
    const p = PLAYERS_2026[pid];
    const d = derivePlayerAnalytics({
      player: p,
      faults: CLEAN_FAULTS,
      proposedPitches: defaultMix(p),
      targetPitchesPerApp: p.pitchesPerApp ?? 20,
      eraMode: "SENSOR_2024_PLUS",
      exposureDecayLambda: 0.035,
      benchmark,
    });
    const topPct = d.topComps[0]?.similarityPct.toFixed(1) ?? "";
    const synced =
      d.report.coachingMarkdown.includes(`${d.effectiveAvgEv.toFixed(1)} mph`) &&
      d.report.executiveMarkdown.includes(topPct) &&
      (p.role === "HITTER" ||
        d.report.coachingMarkdown.includes(d.roleProjection?.projectedCanonicalFip.toFixed(2) ?? ""));
    push(`F6-${f6Idx++}`, "F6: Report Sync", `${p.name} dashboard metrics match Coaching & Exec exports`, synced, `EV ${d.effectiveAvgEv}, Comp ${topPct}%`);
  }
  push("F6-5", "F6: Report Sync", "Scott relief target (17 P/App) updates report FIP dynamically", dScottRel.report.coachingMarkdown.includes(dScottRel.roleProjection?.projectedCanonicalFip.toFixed(2) ?? "NONE"), `FIP ${dScottRel.roleProjection?.projectedCanonicalFip}`);
  const dBazzLegacy = derivePlayerAnalytics({
    player: PLAYERS_2026.bazzana,
    faults: CLEAN_FAULTS,
    proposedPitches: defaultMix(PLAYERS_2026.bazzana),
    targetPitchesPerApp: 20,
    eraMode: "ALL_ERAS_NO_SENSORS",
    exposureDecayLambda: 0.035,
    benchmark,
  });
  push("F6-6", "F6: Report Sync", "Bazzana All-Eras mode syncs top comp into Exec Memo", dBazzLegacy.report.executiveMarkdown.includes(dBazzLegacy.topComps[0].comp.name), dBazzLegacy.topComps[0].comp.name);

  return results;
}

// ============================================================================
// MAIN REACT INTERFACE — VERSION 3.5
// ============================================================================
// The Vite build loads the study from public/. A single-file export supplies it inline.
const embeddedStudy = typeof document === "undefined" ? null : document.getElementById?.("pdp-study");
const studyUrl = embeddedStudy?.textContent
  ? URL.createObjectURL(new Blob([JSON.parse(embeddedStudy.textContent)], { type: "text/html;charset=utf-8" }))
  : "./bullpen-study.html";
// Version 3.3 adds the pitch-level arsenal lab, loaded the same way.
const embeddedArsenal = typeof document === "undefined" ? null : document.getElementById?.("pdp-arsenal");
const arsenalUrl = embeddedArsenal?.textContent
  ? URL.createObjectURL(new Blob([JSON.parse(embeddedArsenal.textContent)], { type: "text/html;charset=utf-8" }))
  : "./arsenal-lab.html";
// Version 3.4 adds the prospect development lab (every 2026 minor leaguer), loaded the same way.
const embeddedProspects = typeof document === "undefined" ? null : document.getElementById?.("pdp-prospects");
const prospectUrl = embeddedProspects?.textContent
  ? URL.createObjectURL(new Blob([JSON.parse(embeddedProspects.textContent)], { type: "text/html;charset=utf-8" }))
  : "./prospect-lab.html";
// 3.3.1: stored pitching profiles checked against Savant's 2026 pitch data and corrected (profile_audit.py).
export const ARSENAL_RECONCILIATION: Record<string, { checked: number; outside: number; corrected: number; open: number }> = Object.fromEntries(
  Object.entries(PROFILE_AUDIT.players).map(([k, p]) => [k, { checked: p.checked, outside: p.outside, corrected: p.corrected, open: p.open }])
);

export default function PlayerDevelopmentPlatform() {
  const [selectedId, setSelectedId] = useState<string>("scott");
  const [compareId, setCompareId] = useState<string>("slaten");
  const [activeTab, setActiveTab] = useState<
    "BULLPEN" | "ARSENAL" | "PROSPECTS" | "OVERVIEW" | "PITCHING" | "HITTING" | "DEFENSE_BASE" | "VALIDATION" | "REPORTS"
  >("OVERVIEW");
  const [arsenalView, setArsenalView] = useState<string>("arsenal");
  const [handedness, setHandedness] = useState<"L" | "R">("L");
  const [eraMode, setEraMode] = useState<"SENSOR_2024_PLUS" | "ALL_ERAS_NO_SENSORS">("SENSOR_2024_PLUS");
  const [faults, setFaults] = useState<FaultFlags>({ ...CLEAN_FAULTS });
  const [exposureLambda, setExposureLambda] = useState<number>(0.035);
  const cohortCsv = EMBEDDED_COHORT_60_CSV;
  const [showAllTests, setShowAllTests] = useState<boolean>(false);

  const player = PLAYERS_2026[selectedId];
  const comparePlayer = PLAYERS_2026[compareId];

  const [customMixMap, setCustomMixMap] = useState<Record<string, PitchUsageInput[]>>(() => {
    const init: Record<string, PitchUsageInput[]> = {};
    for (const k of Object.keys(PLAYERS_2026)) {
      init[k] = PLAYERS_2026[k].arsenal.map((a) => ({
        pitchName: a.name,
        baselineUsagePct: a.usage,
        proposedUsagePct: a.usage,
        observedRvPer100: a.rv100,
      }));
    }
    return init;
  });

  const [targetPitchesMap, setTargetPitchesMap] = useState<Record<string, number>>({
    scott: 85.4,
    slaten: 14.1,
    delauter: 20,
    bazzana: 20,
  });

  const cohort = useMemo(() => parseCohortCsv(cohortCsv), [cohortCsv]);
  const benchmark = useMemo(() => evaluateConversionBenchmarks(cohort), [cohort]);

  const analytics = useMemo(
    () =>
      derivePlayerAnalytics({
        player,
        faults,
        proposedPitches: customMixMap[selectedId],
        targetPitchesPerApp: targetPitchesMap[selectedId],
        eraMode,
        exposureDecayLambda: exposureLambda,
        benchmark,
      }),
    [player, faults, customMixMap, selectedId, targetPitchesMap, eraMode, exposureLambda, benchmark]
  );

  const regressionResults = useMemo(
    () => runRegressionSuite54(cohort, benchmark),
    [cohort, benchmark]
  );
  const passedCount = regressionResults.filter((r) => r.passed).length;

  const updatePitchShare = (idx: number, val: number) => {
    setCustomMixMap((prev) => ({
      ...prev,
      [selectedId]: prev[selectedId].map((item, i) =>
        i === idx ? { ...item, proposedUsagePct: val } : item
      ),
    }));
  };

  const resetAllClean = () => {
    setFaults({ ...CLEAN_FAULTS });
    setCustomMixMap((prev) => ({
      ...prev,
      [selectedId]: PLAYERS_2026[selectedId].arsenal.map((a) => ({
        pitchName: a.name,
        baselineUsagePct: a.usage,
        proposedUsagePct: a.usage,
        observedRvPer100: a.rv100,
      })),
    }));
  };

  const downloadFile = (filename: string, content: string, mime = "text/markdown") => {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  const hasArsenal = selectedId in ARSENAL_RECONCILIATION;
  const openArsenal = (view = "arsenal") => {
    setArsenalView(view);
    setActiveTab("ARSENAL");
  };

  // The lab opens on the selected player's minor league profile when he has one, and on the board otherwise.
  const [prospectView, setProspectView] = useState<string>("");
  const openProspects = (view = "") => {
    setProspectView(view);
    setActiveTab("PROSPECTS");
  };

  if (activeTab === "PROSPECTS") {
    const src = `${prospectUrl}#${prospectView || `player-${player.mlbamId}`}`;
    return (
      <main className="flex h-screen flex-col bg-white text-slate-900" style={{height: "100dvh"}}>
        <div className="flex items-center justify-between gap-2 px-4 py-2 text-sm font-semibold">
          <button type="button" className="rounded px-2 py-2 hover:bg-slate-100" onClick={() => setActiveTab("OVERVIEW")}>
            ← Player profiles
          </button>
          <a href={src} target="_blank" rel="noopener noreferrer" className="text-emerald-800 underline">
            Open lab ↗
          </a>
        </div>
        <iframe title="Prospect development lab" className="block min-h-0 w-full flex-1 border-0" src={src} />
      </main>
    );
  }

  if (activeTab === "ARSENAL") {
    const src = `${arsenalUrl}#${hasArsenal ? selectedId : "scott"}-2026/${arsenalView}`;
    return (
      <main className="flex h-screen flex-col bg-white text-slate-900" style={{height: "100dvh"}}>
        <div className="flex items-center justify-between gap-2 px-4 py-2 text-sm font-semibold">
          <button type="button" className="rounded px-2 py-2 hover:bg-slate-100" onClick={() => setActiveTab("OVERVIEW")}>
            ← Player profiles
          </button>
          <a href={src} target="_blank" rel="noopener noreferrer" className="text-emerald-800 underline">
            Open lab ↗
          </a>
        </div>
        <iframe title="Statcast pitch arsenal lab" className="block min-h-0 w-full flex-1 border-0" src={src} />
      </main>
    );
  }

  // Keep the historical evaluation separate from player-specific simulated edits.
  if (activeTab === "BULLPEN") {
    return (
      <main className="flex h-screen flex-col bg-white text-slate-900" style={{height: "100dvh"}}>
        <div className="flex items-center justify-between gap-2 px-4 py-2 text-sm font-semibold">
          <button type="button" className="rounded px-2 py-2 hover:bg-slate-100" onClick={() => setActiveTab("OVERVIEW")}>
            ← Player profiles
          </button>
          <a href={studyUrl} target="_blank" rel="noopener noreferrer" className="text-emerald-800 underline">
            Open study ↗
          </a>
        </div>
        <iframe title="MLB rotation to bullpen outcomes" className="block min-h-0 w-full flex-1 border-0" src={studyUrl} />
      </main>
    );
  }

  const zoneGrid = handedness === "L" ? player.zoneGridL : player.zoneGridR;

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 font-sans">
      {/* TOP COMMAND HEADER */}
      <header className="bg-white border-b border-slate-200 lg:sticky top-0 z-20 print:hidden">
        <div className="max-w-7xl mx-auto px-4 py-3 flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-2">
              <span className="px-2 py-0.5 text-xs font-mono font-bold bg-slate-900 text-white rounded">
                v3.5
              </span>
              <h1 className="text-lg font-bold tracking-tight text-slate-900">
                MLB Player Development
              </h1>
            </div>
            <p className="text-xs text-slate-500 mt-0.5">
              Four player profiles · 2026 snapshot (ID <code className="font-mono">{EXPECTED_REGISTRY_FNV1A32}</code>) • {cohort.length} legacy cases • {passedCount}/{regressionResults.length} Automated Tests Passing
            </p>
          </div>

          <div className="flex items-center gap-2 flex-wrap">
            {analytics.report.allowVerifiedDownload ? (
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-800 border border-emerald-200">
                <ShieldCheck className="w-3.5 h-3.5" />
                SNAPSHOT_CHECKS_PASSED
              </span>
            ) : (
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-red-50 text-red-800 border border-red-300">
                <Lock className="w-3.5 h-3.5" />
                QUARANTINED ({analytics.report.blockingErrors.length} BLOCKING)
              </span>
            )}
            <button
              onClick={resetAllClean}
              className="inline-flex items-center gap-1 px-2.5 py-1 text-xs font-medium rounded border border-slate-300 bg-white hover:bg-slate-50"
            >
              <RefreshCw className="w-3.5 h-3.5" /> Reset checks
            </button>
          </div>
        </div>

        {/* PLAYER SELECTOR & NAVIGATION */}
        <div className="max-w-7xl mx-auto px-4 pb-2 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2">
          <div className="flex flex-wrap gap-1.5">
            {Object.values(PLAYERS_2026).map((p) => (
              <button
                key={p.id}
                onClick={() => setSelectedId(p.id)}
                className={`px-3 py-1.5 rounded text-xs font-semibold transition ${
                  selectedId === p.id
                    ? "bg-blue-700 text-white shadow-sm"
                    : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                }`}
              >
                {p.name} <span className="opacity-75 font-mono">({p.team} • {p.position})</span>
              </button>
            ))}
          </div>

          <nav className="flex flex-wrap gap-1">
            {(
              [
                ["OVERVIEW", "Overview & Comps"],
                ["BULLPEN", "Bullpen study"],
                ["ARSENAL", "Pitch arsenal lab"],
                ["PROSPECTS", "Prospect lab"],
                ["PITCHING", "Pitching & scenarios"],
                ["HITTING", "Hitting & Bat-Track"],
                ["DEFENSE_BASE", "Defense & Baserunning"],
                ["VALIDATION", `Audit & 54 Tests (${passedCount}/54)`],
                ["REPORTS", "Coaching & Exec Reports"],
              ] as const
            ).map(([id, label]) => (
              <button
                key={id}
                onClick={() => setActiveTab(id)}
                className={`px-2.5 py-1.5 rounded text-xs font-medium ${
                  String(activeTab) === id
                    ? "bg-slate-900 text-white"
                    : "text-slate-600 hover:bg-slate-100"
                }`}
              >
                {label}
              </button>
            ))}
          </nav>
        </div>
      </header>

      {/* QUARANTINE BANNER WHEN ACTIVE */}
      {!analytics.report.allowVerifiedDownload && (
        <div className="max-w-7xl mx-auto px-4 mt-3 print:hidden">
          <div className="bg-red-50 border border-red-300 rounded-lg p-3 text-xs text-red-900">
            <div className="font-bold flex items-center gap-1.5 mb-1">
              <AlertTriangle className="w-4 h-4 text-red-600" />
              HARD QUARANTINE ACTIVE — REPORT DOWNLOADS LOCKED
            </div>
            <ul className="list-disc pl-5 space-y-0.5 font-mono">
              {analytics.report.blockingErrors.map((err, i) => (
                <li key={i}>{err}</li>
              ))}
            </ul>
          </div>
        </div>
      )}

      <main className="max-w-7xl mx-auto px-4 py-4 space-y-4">
        {(activeTab === "OVERVIEW" || activeTab === "PITCHING") && (
          <section className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-emerald-950 p-5 text-white print:hidden">
            <div className="max-w-3xl">
              <div className="text-xs font-semibold uppercase tracking-wider text-emerald-200">Historical outcomes · 1971–2025</div>
              <h2 className="my-1 text-xl font-semibold">From rotation to relief</h2>
              <p className="text-sm text-emerald-50">
                FIP fell in 137 of 232 transitions. See the other 95, change the innings cutoff and inspect the forecasts.
                This separate study uses full MLB seasons. The 60-case workload simulator remains exploratory.
              </p>
            </div>
            <button type="button" onClick={() => setActiveTab("BULLPEN")} className="rounded-md bg-white px-4 py-2 text-sm font-semibold text-emerald-950">
              Explore the study →
            </button>
          </section>
        )}
        {(activeTab === "OVERVIEW" || activeTab === "PITCHING") && (
          <section className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-emerald-900 bg-white p-5 print:hidden">
            <div className="max-w-3xl">
              <div className="text-xs font-semibold uppercase tracking-wider text-emerald-800">Statcast pitch level · Savant exports · updated in 3.3.1</div>
              <h2 className="my-1 text-xl font-semibold text-slate-900">Pitch arsenal lab</h2>
              <p className="text-sm text-slate-700">
                Every pitch from Scott, Slaten and six starters who moved to relief, set against same-handed pitchers league-wide.
                Movement, release point and spin axis, locations, game trends, results by count and whiff models tested on swings they never saw.
              </p>
            </div>
            <button type="button" onClick={() => openArsenal("arsenal")} className="rounded-md bg-emerald-900 px-4 py-2 text-sm font-semibold text-white">
              Open the lab →
            </button>
          </section>
        )}
        {activeTab === "OVERVIEW" && (
          <section className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-emerald-900 bg-white p-5 print:hidden">
            <div className="max-w-3xl">
              <div className="text-xs font-semibold uppercase tracking-wider text-emerald-800">MLB Stats API season totals 2006–2026 · planning and decision support in 3.5</div>
              <h2 className="my-1 text-xl font-semibold text-slate-900">Prospect development lab</h2>
              <p className="text-sm text-slate-700">
                Every 2026 minor leaguer in the 30 farm systems, with a 2027 development plan and timeline, an intervention simulator,
                club depth charts, risk and breakout estimates and printable club reports. Every model and development flag is tested on
                seasons it never saw.
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <button type="button" onClick={() => openProspects()} className="rounded-md border border-emerald-900 px-4 py-2 text-sm font-semibold text-emerald-900">
                {player.name}'s minor league profile
              </button>
              <button type="button" onClick={() => openProspects(`plan-${player.mlbamId}`)} className="rounded-md border border-emerald-900 px-4 py-2 text-sm font-semibold text-emerald-900">
                {player.name}'s 2027 plan
              </button>
              <button type="button" onClick={() => openProspects("board")} className="rounded-md bg-emerald-900 px-4 py-2 text-sm font-semibold text-white">
                Open the prospect lab →
              </button>
            </div>
          </section>
        )}
        {/* PLAYER BIO & RECONCILED 2026 ANCHOR STRIP */}
        <section className="bg-white border border-slate-200 rounded-lg p-4 shadow-sm print:hidden">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-xl font-bold text-slate-900">{player.name}</h2>
                <span className="px-2 py-0.5 text-xs font-mono bg-slate-100 border border-slate-300 rounded">
                  MLBAM #{player.mlbamId} | FG #{player.fangraphsId}
                </span>
                <span className="px-2 py-0.5 text-xs font-semibold bg-blue-50 text-blue-800 rounded">
                  [OBSERVED_2026]
                </span>
              </div>
              <p className="text-xs text-slate-600 mt-1">
                {player.team} • {player.position} • B/T: {player.batsThrows} • Age {player.age} • Service Time{" "}
                <span className="font-mono font-semibold">{player.rosterCompliance.serviceTime}</span> ({player.rosterCompliance.optionsRemaining} MiLB opt) • {player.rosterCompliance.salary2026}
              </p>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 text-right font-mono">
              <div className="bg-slate-50 px-3 py-1.5 rounded border border-slate-200">
                <div className="text-[10px] text-slate-500 uppercase">Pitches / {player.role === "HITTER" ? "PA" : "TBF"}</div>
                <div className="text-sm font-bold">{player.pitches} / {player.paOrTbf}</div>
              </div>
              <div className="bg-slate-50 px-3 py-1.5 rounded border border-slate-200">
                <div className="text-[10px] text-slate-500 uppercase">K% (90% CI)</div>
                <div className="text-sm font-bold">{player.kPct.toFixed(1)}%</div>
                <div className="text-[10px] text-slate-500">{analytics.kCi90[0]}–{analytics.kCi90[1]}%</div>
              </div>
              <div className="bg-slate-50 px-3 py-1.5 rounded border border-slate-200">
                <div className="text-[10px] text-slate-500 uppercase">BB% (90% CI)</div>
                <div className="text-sm font-bold">{player.bbPct.toFixed(1)}%</div>
                <div className="text-[10px] text-slate-500">{analytics.bbCi90[0]}–{analytics.bbCi90[1]}%</div>
              </div>
              <div className="bg-slate-50 px-3 py-1.5 rounded border border-slate-200">
                <div className="text-[10px] text-slate-500 uppercase">Comp Avg EV</div>
                <div className="text-sm font-bold">{analytics.effectiveAvgEv.toFixed(1)} mph</div>
                <div className="text-[10px] text-slate-500">{analytics.evCi90[0]}–{analytics.evCi90[1]} ({player.compBbe} BBE)</div>
              </div>
              <div className="bg-slate-50 px-3 py-1.5 rounded border border-slate-200">
                <div className="text-[10px] text-slate-500 uppercase">
                  {player.role === "PITCHER" ? "Canonical FIP" : "2026 wRC+ / WAR"}
                </div>
                <div className="text-sm font-bold text-blue-800">
                  {player.role === "PITCHER"
                    ? `${analytics.observedCanonicalFip?.toFixed(2)} (${player.fWar} WAR)`
                    : `${player.wrcPlus} (${player.fWar} WAR)`}
                </div>
                <div className="text-[10px] text-slate-500">
                  {player.role === "PITCHER" ? `Regressed: ${analytics.regressedCanonicalFip}` : player.slashLine}
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* TAB 1: OVERVIEW, HISTORICAL COMPS, MILB BRIDGE & PLAYER COMPARISON */}
        {activeTab === "OVERVIEW" && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            {/* Left: Stabilization & Coaching Plan */}
            <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-3">
              <h3 className="text-sm font-bold flex items-center gap-1.5">
                <Activity className="w-4 h-4 text-blue-700" />
                Metric-Specific Reliability & 2027 Plan
              </h3>
              <div className="space-y-2 text-xs">
                {[
                  ["Strikeout Rate (k=70 TBF)", analytics.reliabilities.kPct],
                  ["Walk Rate (k=170 TBF)", analytics.reliabilities.bbPct],
                  ["Competitive Avg EV (k=60 BBE)", analytics.reliabilities.avgEv],
                  [
                    player.role === "PITCHER" ? "Extension/iVB (k=20 Pitches)" : "Barrel% (k=50 BBE)",
                    analytics.reliabilities.kinematicOrBarrel,
                  ],
                ].map(([label, r]) => (
                  <div key={String(label)}>
                    <div className="flex justify-between font-mono text-[11px]">
                      <span>{label}</span>
                      <span className="font-bold">r = {Number(r).toFixed(2)}</span>
                    </div>
                    <div className="h-2 bg-slate-100 rounded overflow-hidden mt-0.5">
                      <div
                        className={`h-full ${Number(r) >= 0.7 ? "bg-red-600" : "bg-blue-600"}`}
                        style={{ width: `${Math.round(Number(r) * 100)}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>

              <div className="border-t border-slate-200 pt-3 space-y-2 text-xs">
                <div>
                  <span className="font-bold text-slate-700">Primary Opportunity [OBSERVED_2026]: </span>
                  {player.coachingPlan.primaryWeakness}
                </div>
                <div>
                  <span className="font-bold text-indigo-700">Intervention [EXPERIMENTAL_PRIOR]: </span>
                  {player.coachingPlan.biomechIntervention}
                </div>
                <div>
                  <span className="font-bold text-emerald-700">2027 Target: </span>
                  {player.coachingPlan.measurableTarget2027}
                </div>
              </div>

              <div className="border-t border-slate-200 pt-3 text-xs">
                <div className="font-bold mb-1">Pre vs. Post In-Season Tracking</div>
                <div className="bg-slate-50 p-2 rounded border border-slate-200 space-y-1 font-mono text-[11px]">
                  <div className="font-sans font-semibold text-slate-800">{player.prePostSplit.metric}</div>
                  <div>Pre: {player.prePostSplit.pre}</div>
                  <div className="text-emerald-800 font-semibold">Post: {player.prePostSplit.post}</div>
                  <div className="font-sans text-slate-500">{player.prePostSplit.status}</div>
                </div>
              </div>
            </div>

            {/* Center: Reproducible Historical Similarity Engine */}
            <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-3">
              <div className="flex items-center justify-between gap-2">
                <h3 className="text-sm font-bold flex items-center gap-1.5">
                  <Users className="w-4 h-4 text-blue-700" />
                  Historical Z-Score Similarity
                </h3>
                <select
                  value={eraMode}
                  onChange={(e) =>
                    setEraMode(e.target.value as "SENSOR_2024_PLUS" | "ALL_ERAS_NO_SENSORS")
                  }
                  className="text-[11px] border border-slate-300 rounded px-2 py-1 bg-white"
                >
                  <option value="SENSOR_2024_PLUS">2024+ Hawk-Eye Era (Includes Bat-Track)</option>
                  <option value="ALL_ERAS_NO_SENSORS">All Eras (Excludes Pre-2023.5 Sensors)</option>
                </select>
              </div>
              <p className="text-[11px] text-slate-500">
                MLB bat-tracking began at the 2023 All-Star Break. Pre-2023.5 comps store{" "}
                <code className="font-mono">batSpeed = null</code> and never fabricate sensor values.
              </p>

              <div className="space-y-2">
                {analytics.topComps.slice(0, 5).map((res) => (
                  <div
                    key={res.comp.id}
                    className="p-2.5 rounded border border-slate-200 bg-slate-50 flex items-center justify-between text-xs"
                  >
                    <div>
                      <div className="font-bold text-slate-900">
                        {res.comp.season} {res.comp.name} ({res.comp.team})
                      </div>
                      <div className="text-[11px] text-slate-500 font-mono">
                        K% {res.comp.kPct}% | BB% {res.comp.bbPct}% | EV {res.comp.avgEv} mph
                        {res.usedBatTracking ? ` | Bat ${res.comp.batSpeed} mph` : " | [No Sensor Claim]"}
                      </div>
                    </div>
                    <div className="text-right font-mono">
                      <div className="text-sm font-bold text-blue-800">{res.similarityPct.toFixed(1)}%</div>
                      <div className="text-[10px] text-slate-500">d={res.euclideanDist} | cos={res.cosineSim}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Right: MiLB-to-MLB Bridge & Cross-Player Comparison */}
            <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-3">
              <h3 className="text-sm font-bold">MiLB-to-MLB Progression & Roster Comparison</h3>
              <div className="space-y-2">
                {player.milbBridge.map((step, i) => (
                  <div key={i} className="p-2 rounded border border-slate-200 text-xs">
                    <div className="flex justify-between font-semibold">
                      <span>{step.seasonLevel}</span>
                      <span className="font-mono text-slate-500">{step.sample}</span>
                    </div>
                    <div className="font-mono text-blue-800 font-bold mt-0.5">{step.headlineStat}</div>
                    <div className="text-[11px] text-slate-600">{step.keyNote}</div>
                  </div>
                ))}
              </div>

              <div className="border-t border-slate-200 pt-3 text-xs space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-bold">Compare Against Peer:</span>
                  <select
                    value={compareId}
                    onChange={(e) => setCompareId(e.target.value)}
                    className="border border-slate-300 rounded px-2 py-0.5 text-xs"
                  >
                    {Object.values(PLAYERS_2026).map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name} ({p.team})
                      </option>
                    ))}
                  </select>
                </div>
                <table className="w-full text-[11px] font-mono border border-slate-200">
                  <thead className="bg-slate-100">
                    <tr>
                      <th className="p-1 text-left">Metric</th>
                      <th className="p-1 text-right">{player.name.split(" ")[1]}</th>
                      <th className="p-1 text-right">{comparePlayer.name.split(" ")[1]}</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr className="border-t">
                      <td className="p-1">K% / BB%</td>
                      <td className="p-1 text-right">{player.kPct}% / {player.bbPct}%</td>
                      <td className="p-1 text-right">{comparePlayer.kPct}% / {comparePlayer.bbPct}%</td>
                    </tr>
                    <tr className="border-t">
                      <td className="p-1">Comp Avg EV</td>
                      <td className="p-1 text-right">{player.storedCompEv} mph</td>
                      <td className="p-1 text-right">{comparePlayer.storedCompEv} mph</td>
                    </tr>
                    <tr className="border-t">
                      <td className="p-1">2026 fWAR</td>
                      <td className="p-1 text-right">{player.fWar}</td>
                      <td className="p-1 text-right">{comparePlayer.fWar}</td>
                    </tr>
                    <tr className="border-t">
                      <td className="p-1">Service / Opts</td>
                      <td className="p-1 text-right">{player.rosterCompliance.serviceTime} ({player.rosterCompliance.optionsRemaining})</td>
                      <td className="p-1 text-right">{comparePlayer.rosterCompliance.serviceTime} ({comparePlayer.rosterCompliance.optionsRemaining})</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* TAB 2: PITCHING DEVELOPMENT, SIMPLEX ARSENAL OPTIMIZER & N=60 ROLE CONVERSION */}
        {activeTab === "PITCHING" && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            {/* Movement SVG & Handedness Heatmap */}
            <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold">Movement Plot (HB vs. iVB) & Zone Heatmap</h3>
                <div className="flex gap-1">
                  {(["L", "R"] as const).map((h) => (
                    <button
                      key={h}
                      onClick={() => setHandedness(h)}
                      className={`px-2 py-0.5 text-xs rounded font-mono ${
                        handedness === h ? "bg-slate-900 text-white" : "bg-slate-100"
                      }`}
                    >
                      vs. {h}HH
                    </button>
                  ))}
                </div>
              </div>

              <svg viewBox="0 0 220 200" className="w-full h-44 bg-slate-50 border border-slate-200 rounded">
                <line x1="110" y1="10" x2="110" y2="190" stroke="#cbd5e1" strokeDasharray="3 3" />
                <line x1="10" y1="100" x2="210" y2="100" stroke="#cbd5e1" strokeDasharray="3 3" />
                <text x="114" y="20" fontSize="8" fill="#64748b">+20&quot; iVB</text>
                <text x="14" y="96" fontSize="8" fill="#64748b">-20&quot; Glove</text>
                <text x="165" y="96" fontSize="8" fill="#64748b">+20&quot; Arm</text>
                {player.arsenal.map((a, idx) => {
                  const cx = 110 + (a.hb / 22) * 90;
                  const cy = 100 - (a.ivb / 22) * 80;
                  const colors = ["#dc2626", "#2563eb", "#059669", "#d97706", "#7c3aed", "#475569"];
                  return (
                    <g key={a.name}>
                      <circle cx={cx} cy={cy} r={Math.max(5, Math.sqrt(a.usage) * 1.8)} fill={colors[idx % colors.length]} fillOpacity="0.82" />
                      <text x={cx + 7} y={cy + 3} fontSize="7.5" fill="#0f172a" fontWeight="bold">
                        {a.name.split(" ")[0]} ({a.velo})
                      </text>
                    </g>
                  );
                })}
              </svg>

              <div>
                <div className="text-xs font-semibold mb-1">3x3 Strike-Zone Usage Share (vs. {handedness}HH)</div>
                <div className="grid grid-cols-3 gap-1 max-w-[180px] mx-auto font-mono text-xs">
                  {zoneGrid.map((pct, idx) => (
                    <div
                      key={idx}
                      className="h-11 flex items-center justify-center rounded border border-slate-300 font-bold"
                      style={{
                        backgroundColor: pct >= 14 ? "#fecaca" : pct >= 11 ? "#fef3c7" : "#eff6ff",
                      }}
                    >
                      {pct}%
                    </div>
                  ))}
                </div>
              </div>

              {hasArsenal && (
                <div className={`rounded border p-2 text-xs ${ARSENAL_RECONCILIATION[selectedId].open ? "border-amber-300 bg-amber-50 text-amber-950" : "border-emerald-200 bg-emerald-50 text-emerald-950"}`}>
                  3.3.1 checked {ARSENAL_RECONCILIATION[selectedId].checked} stored values for {player.name} against his 2026 Statcast pitches and corrected{" "}
                  {ARSENAL_RECONCILIATION[selectedId].corrected}. {ARSENAL_RECONCILIATION[selectedId].open ? `${ARSENAL_RECONCILIATION[selectedId].open} still differ.` : "None still differ."}{" "}
                  <button type="button" onClick={() => openArsenal("method")} className="font-semibold underline">
                    See the audit →
                  </button>{" "}
                  <button type="button" onClick={() => openArsenal("movement")} className="font-semibold underline">
                    Pitch-level movement →
                  </button>
                </div>
              )}
            </div>

            {/* Simplex-Guarded Proposed Arsenal Optimizer */}
            <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold flex items-center gap-1.5">
                  <Sliders className="w-4 h-4 text-blue-700" />
                  Pitch mix scenarios
                </h3>
                <button
                  onClick={() =>
                    setCustomMixMap((prev) => ({
                      ...prev,
                      [selectedId]: normalizeProposedArsenalToSimplex(prev[selectedId]),
                    }))
                  }
                  className="px-2 py-0.5 text-[11px] font-semibold bg-blue-50 text-blue-800 border border-blue-200 rounded hover:bg-blue-100"
                >
                  Normalize to 100.0%
                </button>
              </div>

              <div className="space-y-2 text-xs">
                {customMixMap[selectedId].map((p, idx) => (
                  <div key={p.pitchName} className="space-y-0.5">
                    <div className="flex justify-between font-mono text-[11px]">
                      <span>
                        {p.pitchName} <span className="text-slate-400">(RV/100: {p.observedRvPer100})</span>
                      </span>
                      <span>
                        Base {p.baselineUsagePct}% → <strong>{p.proposedUsagePct.toFixed(1)}%</strong>
                      </span>
                    </div>
                    <input
                      type="range"
                      min={0}
                      max={75}
                      step={0.5}
                      value={p.proposedUsagePct}
                      onChange={(e) => updatePitchShare(idx, Number(e.target.value))}
                      className="w-full"
                    />
                  </div>
                ))}
              </div>

              <div className="pt-2 border-t border-slate-200 text-xs space-y-2">
                <div className="flex justify-between items-center font-mono">
                  <span>Exposure Decay Penalty λ [EXPERIMENTAL]:</span>
                  <span className="font-bold">{exposureLambda.toFixed(3)}</span>
                </div>
                <input
                  type="range"
                  min={0.01}
                  max={0.08}
                  step={0.005}
                  value={exposureLambda}
                  onChange={(e) => setExposureLambda(Number(e.target.value))}
                  className="w-full"
                />

                {analytics.arsenalOutcome.status === "VALID" ? (
                  <div className="p-2.5 rounded bg-emerald-50 border border-emerald-200 font-mono text-xs text-emerald-900">
                    <div>Simplex Sum: {analytics.arsenalOutcome.proposedUsageSumPct.toFixed(1)}% (VALID)</div>
                    <div className="font-bold text-sm mt-0.5">
                      Projected Delta:{" "}
                      {(analytics.arsenalOutcome.projectedRunDelta ?? 0) >= 0 ? "+" : ""}
                      {analytics.arsenalOutcome.projectedRunDelta} Runs
                    </div>
                  </div>
                ) : (
                  <div className="p-2.5 rounded bg-red-50 border border-red-300 font-mono text-xs text-red-900">
                    <div className="font-bold">PROJECTION BLOCKED — INVALID SIMPLEX</div>
                    <div>{analytics.arsenalOutcome.blockingReason}</div>
                  </div>
                )}
              </div>
            </div>

            {/* Unified Canonical FIP & N=60 Ridge LOOCV Role-Conversion Simulator */}
            <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-3">
              <h3 className="text-sm font-bold flex items-center gap-1.5">
                <BarChart3 className="w-4 h-4 text-blue-700" />
                Exploratory workload model · {benchmark.cohortSize} cases
              </h3>

              {player.role === "PITCHER" && analytics.roleProjection ? (
                <div className="space-y-2 text-xs">
                  <div className="flex justify-between font-mono">
                    <span>Target Workload (Pitches / App):</span>
                    <span className="font-bold">{targetPitchesMap[selectedId].toFixed(1)} P/App</span>
                  </div>
                  <input
                    type="range"
                    min={14}
                    max={96}
                    step={0.1}
                    value={targetPitchesMap[selectedId]}
                    onChange={(e) =>
                      setTargetPitchesMap((prev) => ({
                        ...prev,
                        [selectedId]: Number(e.target.value),
                      }))
                    }
                    className="w-full"
                  />
                  <div className="grid grid-cols-2 gap-2 font-mono bg-slate-50 p-2.5 rounded border border-slate-200">
                    <div>
                      <div className="text-[10px] text-slate-500">Projected FF Velo</div>
                      <div className="text-sm font-bold">{analytics.roleProjection.projectedVelo} mph</div>
                    </div>
                    <div>
                      <div className="text-[10px] text-slate-500">Canonical Proj FIP</div>
                      <div className="text-sm font-bold text-blue-800">
                        {analytics.roleProjection.projectedCanonicalFip.toFixed(2)}
                      </div>
                    </div>
                    <div>
                      <div className="text-[10px] text-slate-500">Illustrative FIP range</div>
                      <div className="text-xs font-semibold">
                        {analytics.roleProjection.fipCi90[0]} – {analytics.roleProjection.fipCi90[1]}
                      </div>
                    </div>
                    <div>
                      <div className="text-[10px] text-slate-500">Proj K% / BB%</div>
                      <div className="text-xs font-semibold">
                        {analytics.roleProjection.projectedRates.kPct}% / {analytics.roleProjection.projectedRates.bbPct}%
                      </div>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="p-2.5 bg-slate-50 border border-slate-200 rounded text-xs text-slate-600">
                  Select Christian Scott or Justin Slaten to run live pitcher workload conversion. Cohort LOOCV benchmark summary below applies platform-wide.
                </div>
              )}

              <div className="border-t border-slate-200 pt-2 text-xs space-y-1.5">
                <div className="font-bold">Legacy sample · within-sample model selection</div>
                <p>All 60 pitchers gained velocity and 59 improved FIP in this selected sample. Use these scenarios for exploration. Performance on new conversions remains untested.</p>
                <table className="w-full font-mono text-[11px] border border-slate-200">
                  <thead className="bg-slate-100">
                    <tr>
                      <th className="p-1 text-left">Model</th>
                      <th className="p-1 text-right">LOOCV RMSE</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr className="border-t">
                      <td className="p-1">M0: Zero-Change Starter FIP</td>
                      <td className="p-1 text-right">{benchmark.rmseZeroChange.toFixed(3)}</td>
                    </tr>
                    <tr className="border-t">
                      <td className="p-1">M1: Historical Mean FIP Shift</td>
                      <td className="p-1 text-right">{benchmark.rmseHistoricalMeanShift.toFixed(3)}</td>
                    </tr>
                    <tr className="border-t">
                      <td className="p-1">M2a: Unregularized OLS (λ=0)</td>
                      <td className="p-1 text-right">{benchmark.rmseUnregularizedOls.toFixed(3)}</td>
                    </tr>
                    <tr className="border-t bg-emerald-50 font-bold text-emerald-900">
                      <td className="p-1">M2b: Ridge Rate-Elasticity (λ*={benchmark.optimalLambda})</td>
                      <td className="p-1 text-right">{benchmark.rmseRidgeRegression.toFixed(3)}</td>
                    </tr>
                  </tbody>
                </table>
                <div className="flex items-center justify-between pt-1">
                  <span className="text-[11px] text-slate-500">
                    Active Gate: <strong className="font-mono">{benchmark.selectedEstimator}</strong>
                  </span>
                  <button
                    onClick={() =>
                      downloadFile("starter_to_reliever_cohort_60.csv", cohortCsv, "text/csv")
                    }
                    className="inline-flex items-center gap-1 px-2 py-1 text-[11px] font-semibold bg-slate-900 text-white rounded"
                  >
                    <Download className="w-3 h-3" /> 60-Pitcher CSV
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* TAB 3: HITTING DEVELOPMENT, SWING-TAKE & HAWK-EYE BAT TRACKING */}
        {activeTab === "HITTING" && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-3">
              <h3 className="text-sm font-bold">Statcast Swing-Take Concentric Zone Ledger</h3>
              <table className="w-full text-xs font-mono border border-slate-200">
                <thead className="bg-slate-100">
                  <tr>
                    <th className="p-1.5 text-left">Zone</th>
                    <th className="p-1.5 text-right">Pitch %</th>
                    <th className="p-1.5 text-right">2026 Run Value</th>
                  </tr>
                </thead>
                <tbody>
                  {[
                    ["Heart", player.zones.heart, player.zones.rvHeart],
                    ["Shadow", player.zones.shadow, player.zones.rvShadow],
                    ["Chase", player.zones.chase, player.zones.rvChase],
                    ["Waste", player.zones.waste, player.zones.rvWaste],
                  ].map(([z, pct, rv]) => (
                    <tr key={String(z)} className="border-t">
                      <td className="p-1.5 font-sans font-semibold">{z}</td>
                      <td className="p-1.5 text-right">{Number(pct).toFixed(1)}%</td>
                      <td
                        className={`p-1.5 text-right font-bold ${
                          Number(rv) >= 0 ? "text-emerald-700" : "text-red-700"
                        }`}
                      >
                        {Number(rv) >= 0 ? `+${rv}` : rv} RV
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <div className="text-xs text-slate-600">
                Chase%: <strong className="font-mono">{player.chasePct}%</strong> • Whiff%:{" "}
                <strong className="font-mono">{player.whiffPct}%</strong> • xwOBA:{" "}
                <strong className="font-mono">{player.xwOba.toFixed(3)}</strong> (Observed wOBA{" "}
                <strong className="font-mono">{player.wOba.toFixed(3)}</strong>)
              </div>
            </div>

            <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-3">
              <h3 className="text-sm font-bold">Hawk-Eye Bat Speed vs. Swing Length (2026)</h3>
              <svg viewBox="0 0 240 180" className="w-full h-44 bg-slate-50 border border-slate-200 rounded">
                <line x1="120" y1="10" x2="120" y2="170" stroke="#cbd5e1" strokeDasharray="3 3" />
                <line x1="15" y1="90" x2="225" y2="90" stroke="#cbd5e1" strokeDasharray="3 3" />
                <text x="18" y="22" fontSize="7.5" fill="#059669" fontWeight="bold">Compact + Fast (Ideal)</text>
                <text x="135" y="22" fontSize="7.5" fill="#2563eb">Long + Power</text>
                <text x="18" y="164" fontSize="7.5" fill="#64748b">Contact / Slap</text>
                <text x="135" y="164" fontSize="7.5" fill="#dc2626">Long + Slow</text>
                {[PLAYERS_2026.delauter, PLAYERS_2026.bazzana].map((h) => {
                  const x = 120 + (((h.swingLength ?? 7.3) - 7.3) / 0.8) * 85;
                  const y = 90 - (((h.batSpeed ?? 71.5) - 71.5) / 6.0) * 65;
                  return (
                    <g key={h.id}>
                      <circle
                        cx={x}
                        cy={y}
                        r={selectedId === h.id ? 7 : 5}
                        fill={h.id === "delauter" ? "#dc2626" : "#2563eb"}
                      />
                      <text x={x + 8} y={y + 3} fontSize="8" fontWeight="bold" fill="#0f172a">
                        {h.name.split(" ")[1]} ({h.batSpeed} mph / {h.swingLength} ft)
                      </text>
                    </g>
                  );
                })}
              </svg>
              <p className="text-[11px] text-slate-600">
                DeLauter generates <strong>91.4 mph Avg EV</strong> on a league-average 71.5 mph bat speed via elite <strong>35.0% Squared-Up%</strong>. Bazzana (69.8 mph / 7.3 ft) targets a compact 7.05 ft top-rail path to boost his 30.0% Sweet-Spot%.
              </p>
            </div>

            <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-3">
              <h3 className="text-sm font-bold">Competitive BBE vs. Bunt Reconciliation Ledger</h3>
              <div className="bg-slate-50 p-3 rounded border border-slate-200 font-mono text-xs space-y-1.5">
                <div>Competitive BBE: <strong>{player.compBbe}</strong></div>
                <div>Excluded Bunts: <strong>{player.buntBbe}</strong></div>
                <div>Snapshot Avg EV: <strong>{SAVANT_REFERENCE_REGISTRY[player.id].avgEvComp.toFixed(1)} mph</strong></div>
                <div>Active Platform Avg EV: <strong>{analytics.effectiveAvgEv.toFixed(1)} mph</strong></div>
                <div>Hard-Hit% (&gt;=95 mph): <strong>{player.hardHitPct}%</strong></div>
                <div>Barrel%: <strong>{player.barrelPct}%</strong></div>
              </div>
              <p className="text-[11px] text-slate-500">
                This exercise uses stored averages and bunt counts. Confirm event definitions against pitch records before comparing seasons.
              </p>
            </div>
          </div>
        )}

        {/* TAB 4: DEFENSIVE & BASERUNNING DEVELOPMENT */}
        {activeTab === "DEFENSE_BASE" && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-3">
              <h3 className="text-sm font-bold">Defensive Evaluation & Positional Suitability</h3>
              <div className="grid grid-cols-3 gap-2 font-mono text-xs">
                <div className="p-2.5 bg-slate-50 rounded border">
                  <div className="text-[10px] text-slate-500">2026 OAA</div>
                  <div className="text-base font-bold">{player.oaa >= 0 ? `+${player.oaa}` : player.oaa} OAA</div>
                </div>
                <div className="p-2.5 bg-slate-50 rounded border">
                  <div className="text-[10px] text-slate-500">Arm Strength</div>
                  <div className="text-base font-bold">{player.armStrength} mph</div>
                </div>
                <div className="p-2.5 bg-slate-50 rounded border">
                  <div className="text-[10px] text-slate-500">Role / Hold</div>
                  <div className="text-xs font-bold">
                    {player.holdTimeSec ? `${player.holdTimeSec}s to plate` : player.position}
                  </div>
                </div>
              </div>
              <p className="text-xs text-slate-700">
                {player.role === "PITCHER"
                  ? `${player.pfpGrade}. Slide-step target <= 1.25s to cap stolen-base break-even below 75%.`
                  : player.id === "delauter"
                  ? "2026 MLB Fielding: 68 G RF (559.2 INN, 1.000 FPCT, +2 OAA, 91.4 mph arm) + 60 G DH. Corner-OF + DH rotation preserves lower-half health while capturing +2 OAA value."
                  : "2026 MLB Fielding: 113 G at 2B (984.1 INN, .983 FPCT, 53 DP, +1 OAA). 77.5 mph arm strength (11th pct) precludes SS/3B, making quick-transfer 2B pivots his core defensive lever."}
              </p>
            </div>

            <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-3">
              <h3 className="text-sm font-bold">Baserunning & RE24 Break-Even Efficiency</h3>
              <div className="grid grid-cols-2 gap-2 font-mono text-xs">
                <div className="p-2.5 bg-slate-50 rounded border">
                  <div className="text-[10px] text-slate-500">Sprint Speed</div>
                  <div className="text-base font-bold">
                    {player.sprintSpeed ? `${player.sprintSpeed} ft/s` : "Pitcher Hold"}
                  </div>
                </div>
                <div className="p-2.5 bg-slate-50 rounded border">
                  <div className="text-[10px] text-slate-500">SB Conversion / Allowed</div>
                  <div className="text-sm font-bold">{player.sbSuccess}</div>
                </div>
              </div>
              <p className="text-xs text-slate-700">
                {player.role === "HITTER"
                  ? `RE24 stolen-base break-even threshold is 75.0%. ${player.name} posted ${player.sbPct.toFixed(1)}% in 2026 (${player.id === "delauter" ? "+9.6 pp above break-even via selective RHP jump reads" : "+1.0 pp above break-even; first-move lead refinement needed to turn 28.3 ft/s speed into 82%+ conversion"}).`
                  : `Runner-control focus: vary hold timing and pickoff rhythm on 1.0B leads >11.5 ft (${player.sbSuccess}).`}
              </p>
            </div>
          </div>
        )}

        {/* TAB 5: EXECUTABLE VALIDATION, FAULT SANDBOX, METHODOLOGY & 54 REGRESSION TESTS */}
        {activeTab === "VALIDATION" && (
          <div className="space-y-4">
            {/* Fault-Injection Sandbox */}
            <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-sm font-bold flex items-center gap-1.5">
                  <FlaskConical className="w-4 h-4 text-purple-700" />
                  Deliberate Fault-Injection Sandbox (Proves Audit & Quarantine Blocking)
                </h3>
                <button
                  onClick={resetAllClean}
                  className="px-2.5 py-1 text-xs font-semibold bg-slate-900 text-white rounded"
                >
                  Reset checks
                </button>
              </div>
              <div className="flex flex-wrap gap-2 text-xs">
                {[
                  ["tamperStoredEv99", "Inject 99.9 mph Stored EV"],
                  ["includeBuntsBug", "Include bunts in exit velocity"],
                  ["inflateObservedUsage20", "Add 20 percentage points to observed usage"],
                  ["corruptZonePlus15", "Add 15 percentage points to chase share"],
                  ["injectAnachronisticBatSpeed", "Inject 2012 Kinsler Bat Speed"],
                  ["tamperRegistrySig", "Simulate registry mismatch"],
                ].map(([key, label]) => {
                  const k = key as keyof FaultFlags;
                  return (
                    <button
                      key={key}
                      onClick={() => setFaults((f) => ({ ...f, [k]: !f[k] }))}
                      className={`px-2.5 py-1.5 rounded border font-mono text-[11px] font-semibold ${
                        faults[k]
                          ? "bg-red-600 text-white border-red-700"
                          : "bg-slate-50 text-slate-800 border-slate-300 hover:bg-slate-100"
                      }`}
                    >
                      {faults[k] ? "ACTIVE: " : "Test: "}
                      {label}
                    </button>
                  );
                })}
                <button
                  onClick={() => updatePitchShare(0, customMixMap[selectedId][0].baselineUsagePct + 20)}
                  className="px-2.5 py-1.5 rounded border border-amber-400 bg-amber-50 text-amber-900 font-mono text-[11px] font-semibold"
                >
                  Test: +20% Proposed Pitch Mix (120% Simplex)
                </button>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-2 pt-2">
                {analytics.auditChecks.map((chk) => (
                  <div
                    key={chk.id}
                    className={`p-2.5 rounded border text-xs ${
                      chk.status === "PASS"
                        ? "bg-emerald-50/50 border-emerald-200"
                        : chk.status === "WARN"
                        ? "bg-amber-50 border-amber-300"
                        : "bg-red-50 border-red-300"
                    }`}
                  >
                    <div className="flex items-center justify-between font-mono font-bold">
                      <span className="flex items-center gap-1">
                        {chk.status === "PASS" ? (
                          <CheckCircle2 className="w-3.5 h-3.5 text-emerald-700" />
                        ) : chk.status === "WARN" ? (
                          <AlertTriangle className="w-3.5 h-3.5 text-amber-700" />
                        ) : (
                          <XCircle className="w-3.5 h-3.5 text-red-700" />
                        )}
                        {chk.id}
                      </span>
                      <span>
                        {chk.status} ({chk.durationMs} ms)
                      </span>
                    </div>
                    <div className="text-[11px] text-slate-700 mt-1">{chk.detail}</div>
                  </div>
                ))}
              </div>
            </div>

            {/* 54-Case Automated Regression Matrix */}
            <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold flex items-center gap-1.5">
                  <Database className="w-4 h-4 text-blue-700" />
                  54-Case Automated Regression Suite ({passedCount}/{regressionResults.length} Passing)
                </h3>
                <button
                  onClick={() => setShowAllTests((s) => !s)}
                  className="text-xs font-semibold text-blue-700 underline"
                >
                  {showAllTests ? "Collapse Table" : "Inspect All 54 Assertions"}
                </button>
              </div>
              {showAllTests && (
                <div className="max-h-80 overflow-y-auto border border-slate-200 rounded">
                  <table className="w-full text-[11px] font-mono">
                    <thead className="bg-slate-100 sticky top-0">
                      <tr>
                        <th className="p-1.5 text-left">ID</th>
                        <th className="p-1.5 text-left">Family</th>
                        <th className="p-1.5 text-left">Assertion</th>
                        <th className="p-1.5 text-right">Observed</th>
                        <th className="p-1.5 text-center">Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {regressionResults.map((t) => (
                        <tr key={t.id} className="border-t">
                          <td className="p-1.5 font-bold">{t.id}</td>
                          <td className="p-1.5">{t.family}</td>
                          <td className="p-1.5 font-sans">{t.name}</td>
                          <td className="p-1.5 text-right">{t.actual}</td>
                          <td className="p-1.5 text-center font-bold text-emerald-700">
                            {t.passed ? "PASS" : "FAIL"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        )}

        {/* TAB 6: GUARDED PRINTABLE COACHING SHEET & EXECUTIVE MEMORANDUM */}
        {activeTab === "REPORTS" && (
          <div className="space-y-4">
            <div className="bg-white border border-slate-200 rounded-lg p-4 flex flex-wrap items-center justify-between gap-2 print:hidden">
              <div className="text-xs">
                <strong>Export Clearance Gate:</strong>{" "}
                <span className="font-mono font-bold">{analytics.report.badge}</span>
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  disabled={!analytics.report.allowVerifiedDownload}
                  onClick={() =>
                    downloadFile(`${player.id}_2027_coaching_plan_v3_3_1.md`, analytics.report.coachingMarkdown)
                  }
                  className="inline-flex items-center gap-1 px-3 py-1.5 rounded text-xs font-semibold bg-blue-700 text-white disabled:opacity-40 disabled:cursor-not-allowed"
                >
                  <FileText className="w-3.5 h-3.5" /> Download Coaching .MD
                </button>
                <button
                  disabled={!analytics.report.allowVerifiedDownload}
                  onClick={() =>
                    downloadFile(`${player.id}_2027_exec_memo_v3_3_1.md`, analytics.report.executiveMarkdown)
                  }
                  className="inline-flex items-center gap-1 px-3 py-1.5 rounded text-xs font-semibold bg-slate-900 text-white disabled:opacity-40 disabled:cursor-not-allowed"
                >
                  <Download className="w-3.5 h-3.5" /> Download Exec Memo .MD
                </button>
                <button
                  disabled={!analytics.report.allowVerifiedDownload}
                  onClick={() => window.print()}
                  className="inline-flex items-center gap-1 px-3 py-1.5 rounded text-xs font-semibold border border-slate-300 bg-white hover:bg-slate-50 disabled:opacity-40 disabled:cursor-not-allowed"
                >
                  <Printer className="w-3.5 h-3.5" /> Print reports
                </button>
              </div>
            </div>

            {analytics.report.openDataDifferences.length > 0 ? (
              <div className="rounded-lg border border-amber-300 bg-amber-50 p-4 text-xs text-amber-950 print:hidden" role="alert">
                <strong>
                  {analytics.report.openDataDifferences.length} stored value{analytics.report.openDataDifferences.length === 1 ? "" : "s"} still
                  differ from the pitch data.
                </strong>{" "}
                Both reports list them at the top. Check them before sending either report.
                <ul className="mt-1 list-disc pl-5">
                  {analytics.report.openDataDifferences.map((x) => (
                    <li key={x}>{x}</li>
                  ))}
                </ul>
              </div>
            ) : (
              <div className="rounded-lg border border-slate-200 bg-white p-3 text-xs text-slate-700 print:hidden">
                <strong>Data checks:</strong> {analytics.report.dataNotes.join(" ")}
              </div>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <div className="bg-white border border-slate-200 rounded-lg p-4">
                <div className="text-xs font-bold uppercase text-slate-500 mb-2">
                  Department 1-Page Coaching Development Card
                </div>
                <pre className="whitespace-pre-wrap font-mono text-xs text-slate-800 leading-relaxed">
                  {analytics.report.coachingMarkdown}
                </pre>
              </div>
              <div className="bg-white border border-slate-200 rounded-lg p-4 print:hidden">
                <div className="text-xs font-bold uppercase text-slate-500 mb-2">
                  Front-Office Executive & Roster Memorandum
                </div>
                <pre className="whitespace-pre-wrap font-mono text-xs text-slate-800 leading-relaxed">
                  {analytics.report.executiveMarkdown}
                </pre>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
