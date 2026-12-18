# What carries the dot's suppression of song (DEC-046 follow-up; descriptive, post-test-set DEC-032)

Virgin female, sweep point 1, dot_right against empty, seeds 0-199, the held-out file's model and scene (not run through the runner; TEST_RUNS.yaml untouched). Drive = weight x presynaptic sign x extra spikes per tap (dot minus empty, every tap).

## dopamine state (scored) (test_vision_da)

Yes rate 0.420 -> 0.130; song-neuron spikes per tap 0.70 -> 0.14; P1 spikes 60.1 -> 56.4.

### Into pIP10/pMP2, by presynaptic type

| type | sign | drive |
|---|---|---|
| AVLP710m | -1 | -5771.3 |
| aSP22 | +1 | -932.0 |
| AVLP712m | -1 | 612.4 |
| IN05B008 | -1 | -437.8 |
| AVLP717m | +1 | -348.4 |
| IN03B024 | -1 | 316.3 |
| PVLP076 | +1 | -301.5 |
| AOTU100m | +1 | 270.1 |
| mAL_m2b | -1 | 251.6 |
| vPR9_a | -1 | 242.4 |
| DNp02 | +1 | 212.2 |
| OA-VUMa8 | +1 | 205.1 |

### One hop back: into AVLP710m (extra spikes +14.3 per tap)

| type | sign | drive |
|---|---|---|
| PVLP069 | +1 | 5673.1 |
| OA-VUMa8 | +1 | 1315.1 |
| PLP019 | -1 | -794.5 |
| CL366 | -1 | -401.1 |
| AVLP316 | +1 | -399.1 |
| PVLP151 | +1 | 351.9 |
| AVLP076 | -1 | -308.2 |
| AVLP080 | -1 | -202.3 |
| WED195 | -1 | -198.7 |
| AVLP449 | -1 | -190.1 |
| AOTU100m | +1 | 161.9 |
| CB1852 | +1 | 152.7 |

### One hop back: into aSP22 (extra spikes -6.7 per tap)

| type | sign | drive |
|---|---|---|
| PS100 | -1 | -2659.7 |
| PVLP149 | +1 | -972.1 |
| AOTU041 | -1 | -892.7 |
| AVLP316 | +1 | -888.4 |
| PLP092 | +1 | 716.6 |
| PLP019 | -1 | -515.7 |
| DNbe001 | +1 | 323.1 |
| GNG638 | -1 | -296.8 |
| AVLP712m | -1 | 295.2 |
| aSP22 | +1 | -274.9 |
| GNG282 | +1 | 233.8 |
| GNG091 | -1 | -231.7 |

### One hop back: into IN05B008 (extra spikes +8.9 per tap)

| type | sign | drive |
|---|---|---|
| INXXX023 | +1 | 2788.3 |
| IN05B008 | -1 | -2012.6 |
| IN07B006 | +1 | 520.7 |
| DNg90 | -1 | -430.6 |
| DNa11 | +1 | 360.3 |
| AN06B088 | -1 | -209.6 |
| DNge043 | +1 | 123.4 |
| IN12A002 | +1 | -117.6 |
| DNpe002 | +1 | -79.9 |
| DNb05 | +1 | 64.0 |
| aSP22 | +1 | -46.9 |
| DNge103 | -1 | -37.5 |

### One hop back: into AVLP717m (extra spikes -1.1 per tap)

| type | sign | drive |
|---|---|---|
| WED195 | -1 | -1352.3 |
| OA-VUMa8 | +1 | 820.4 |
| LT84 | +1 | 750.8 |
| SMP163 | -1 | -707.2 |
| AVLP316 | +1 | -384.8 |
| CB1852 | +1 | 289.7 |
| CRE100 | -1 | -275.2 |
| OA-VUMa1 | +1 | 242.5 |
| pC1_3b | +1 | -226.7 |
| AVLP710m | -1 | -212.3 |
| WED104 | -1 | -200.5 |
| AVLP538 | +1 | 179.5 |

### Two hops back: into PVLP069, AVLP710m's strongest excitatory driver (extra spikes +47.0 per tap)

| type | sign | drive |
|---|---|---|
| LPLC2 | +1 | 24112.6 |
| PVLP151 | +1 | 3124.1 |
| PVLP011 | -1 | -2373.2 |
| AVLP535 | -1 | -1489.5 |
| DNp04 | +1 | 402.5 |
| AVLP537 | -1 | -312.9 |
| PVLP093 | -1 | -288.1 |
| PVLP017 | -1 | -225.3 |
| WED195 | -1 | -221.1 |
| OA-VUMa8 | +1 | 193.0 |
| AVLP016 | -1 | -156.9 |
| PVLP010 | -1 | -107.6 |

### Types whose spikes changed most (summed per tap)

| type | extra spikes |
|---|---|
| T5d | +6305.0 |
| T5a | +5741.0 |
| T5c | +5323.2 |
| T4c | +5045.5 |
| T4d | +4746.2 |
| Tm2 | +4675.9 |
| T1 | +4277.1 |
| T4b | +3308.2 |
| T4a | +3098.3 |
| Tm4 | +2812.2 |
| T5b | +2773.0 |
| Tm9 | +2382.4 |

## wiring alone (test_vision)

Yes rate 0.050 -> 0.025; song-neuron spikes per tap 0.07 -> 0.03; P1 spikes 47.9 -> 44.6.

### Into pIP10/pMP2, by presynaptic type

| type | sign | drive |
|---|---|---|
| AVLP710m | -1 | -5726.0 |
| aSP22 | +1 | -932.7 |
| AVLP712m | -1 | 522.0 |
| IN05B008 | -1 | -457.7 |
| PVLP076 | +1 | -303.3 |
| AOTU100m | +1 | 271.0 |
| mAL_m2b | -1 | 252.6 |
| DNp02 | +1 | 212.6 |
| OA-VUMa8 | +1 | 204.4 |
| AVLP316 | +1 | -202.3 |
| IN12B009 | -1 | -191.1 |
| AVLP717m | +1 | -183.5 |

### One hop back: into AVLP710m (extra spikes +14.2 per tap)

| type | sign | drive |
|---|---|---|
| PVLP069 | +1 | 5664.7 |
| OA-VUMa8 | +1 | 1310.7 |
| PLP019 | -1 | -789.6 |
| CL366 | -1 | -423.2 |
| AVLP316 | +1 | -408.9 |
| PVLP151 | +1 | 357.2 |
| AVLP076 | -1 | -305.6 |
| AVLP080 | -1 | -201.0 |
| WED195 | -1 | -200.4 |
| AVLP449 | -1 | -188.1 |
| AOTU100m | +1 | 163.5 |
| CB1852 | +1 | 148.5 |

### One hop back: into aSP22 (extra spikes -6.7 per tap)

| type | sign | drive |
|---|---|---|
| PS100 | -1 | -2760.9 |
| PVLP149 | +1 | -965.0 |
| AVLP316 | +1 | -906.7 |
| AOTU041 | -1 | -893.5 |
| PLP092 | +1 | 679.9 |
| PLP019 | -1 | -512.1 |
| DNbe001 | +1 | 320.3 |
| GNG638 | -1 | -318.5 |
| aSP22 | +1 | -275.1 |
| AVLP712m | -1 | 251.0 |
| GNG091 | -1 | -237.5 |
| GNG282 | +1 | 235.2 |

### One hop back: into IN05B008 (extra spikes +9.3 per tap)

| type | sign | drive |
|---|---|---|
| INXXX023 | +1 | 2832.2 |
| IN05B008 | -1 | -2103.5 |
| IN07B006 | +1 | 534.6 |
| DNg90 | -1 | -426.5 |
| DNa11 | +1 | 369.0 |
| AN06B088 | -1 | -218.8 |
| DNge043 | +1 | 123.5 |
| DNpe002 | +1 | -80.5 |
| DNb05 | +1 | 72.4 |
| aSP22 | +1 | -47.0 |
| DNge103 | -1 | -35.0 |
| DNge037 | +1 | -34.6 |

### One hop back: into PVLP076 (extra spikes -11.5 per tap)

| type | sign | drive |
|---|---|---|
| PVLP010 | -1 | -8416.2 |
| LPLC2 | +1 | 3729.8 |
| PVLP011 | -1 | -1682.2 |
| PVLP018 | -1 | -1233.4 |
| AVLP080 | -1 | -989.8 |
| PLP148 | +1 | 795.8 |
| PLP256 | -1 | -636.7 |
| WED104 | -1 | -603.9 |
| PVLP069 | +1 | 560.0 |
| PVLP030 | -1 | -504.6 |
| OA-VUMa8 | +1 | 481.0 |
| LPLC1 | +1 | 447.6 |

### Two hops back: into PVLP069, AVLP710m's strongest excitatory driver (extra spikes +47.0 per tap)

| type | sign | drive |
|---|---|---|
| LPLC2 | +1 | 24105.2 |
| PVLP151 | +1 | 3175.2 |
| PVLP011 | -1 | -2377.6 |
| AVLP535 | -1 | -1486.3 |
| DNp04 | +1 | 401.6 |
| AVLP537 | -1 | -309.6 |
| PVLP093 | -1 | -286.6 |
| PVLP017 | -1 | -258.5 |
| WED195 | -1 | -230.4 |
| OA-VUMa8 | +1 | 192.4 |
| AVLP016 | -1 | -150.8 |
| PVLP010 | -1 | -106.9 |

### Types whose spikes changed most (summed per tap)

| type | extra spikes |
|---|---|
| T5d | +6305.1 |
| T5a | +5741.2 |
| T5c | +5323.2 |
| T4c | +5045.5 |
| T4d | +4746.3 |
| Tm2 | +4675.9 |
| T1 | +4277.1 |
| T4b | +3308.1 |
| T4a | +3098.3 |
| Tm4 | +2812.3 |
| T5b | +2773.3 |
| Tm9 | +2382.4 |

Run at `5070cfe`.
