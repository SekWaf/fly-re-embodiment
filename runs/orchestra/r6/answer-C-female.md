# Female map check of the wind loop

Observation, not a test. Wiring and saved counts only. The crossing input onto PS234 and PS261 totals **232/160 male** and **161/159 female** (L→R/R→L). Female PS322/PS019/PS059 counterparts are almost silent without smell. Female DNa02 is left-biased.

## Annotation matches

Each MaleCNS v1.0 population has a FlyWire v783 match at least at family level. PS196 uses shared `hemibrain_type`, and PS261 includes both female types under the compound hemibrain label. WEDPN16_d uses CB3540 plus CB3648 in shared supertype 16210. Individual PS196_a/b and CB3648a/b assignments remain unresolved by the annotations.

|Male type|Male flywireType|Male hemibrain_type|Female cell_type|Cells/side M:F|
|---|---|---|---|---|
|AMMC012|CB0404|(hb2032849765)|CB0404|1:1|
|PS234|PS234|PS234|PS234|1:1|
|PS047_a|PS047a|PS047|PS047a|1:1|
|PS047_b|PS047b|PS047|PS047b|1:1|
|PS196_a/b|PS196|PS196|PS196a, PS196b|2:2|
|PS261|PS261,CB0295|PS235,PS261|CB0295, PS235,PS261|2:2|
|PS099_b|PS099a|PS099|PS099a|1:1|
|WEDPN16_d|CB3540, CB3648a, CB3648b|WEDPN16_d|CB3540, CB3648|3:3|
|LAL156_a|LAL156a|LAL156|LAL156a|1:1|
|LAL138|LAL138|LAL138|LAL138|1:1|
|PS292|PS292|PS292|PS292|2:2|
|CB3746|CB3746|-|CB3746|2:2|
|PS322|CB0564|(hb5813078223)|CB0564|1:1|
|PS019|PS019|PS019|PS019|2:2|
|PS059|PS059|PS059|PS059|2:2|
|DNa02|DNa02|DNa02|DNa02|1:1|

## Synapses

Raw counts cover the directed web among loop cells and PS059, AMMC012→loop, and the three brake links. Each entry is `target=male:female`. Compare L→R/R→L for crossing and L→L/R→R for same-side. An omitted target has zero in both maps for that orientation. `[M]` or `[F]` means only that map has a larger/smaller ratio strictly above 1.30. One-sided links have infinite ratios. An absent pair has an undefined ratio.

|Source|Crossing targets (LR/RL)|Same-side targets (LL/RR)|
|---|---|---|
|PS234|`PS099_b=6/6:0/7[F]`|`PS047_a=220/237:134/189[F]`, `PS047_b=217/208:118/104`, `PS196=71/84:35/44`, `PS261=6/17:3/9`, `PS099_b=48/56:121/119`, `LAL156_a=2/0:0/1`, `PS292=3/6:3/0`, `CB3746=120/128:54/90[F]`, `PS059=9/0:4/14`|
|PS047_a|`PS196=2/4:0/0`, `PS099_b=0/2:0/0`|`PS234=3/8:2/2[M]`, `PS047_b=85/91:35/32`, `PS196=542/573:489/603`, `PS261=3/3:3/1[F]`, `PS099_b=1/6:1/4`, `WEDPN16_d=0/1:0/1`, `PS292=202/279:96/128`, `CB3746=0/3:2/1`, `PS059=2/2:0/2[F]`|
|PS047_b|`PS196=22/36:20/21[M]`, `PS099_b=2/3:0/0`|`PS234=0/0:0/2`, `PS047_a=12/3:0/1`, `PS196=847/822:646/707`, `PS261=7/1:1/2`, `PS099_b=4/2:4/3`, `WEDPN16_d=1/0:0/0`, `PS292=96/105:61/79`, `CB3746=5/22:12/28`, `PS059=1/0:0/1`|
|PS196|`PS047_a=5/2:0/2`, `PS047_b=2/3:3/3[M]`, `PS196=8/16:11/4`, `PS261=16/49:13/12[M]`, `PS099_b=234/227:441/369`, `WEDPN16_d=353/507:261/312[M]`, `LAL138=0/2:0/0`, `PS292=2/2:0/1[F]`, `CB3746=0/0:2/0`, `PS059=347/319:296/295`|`PS234=1/0:0/0`, `PS047_a=0/1:2/1`, `PS047_b=3/4:5/2`, `PS196=15/7:4/3`, `PS261=3/3:0/2[F]`, `PS099_b=1/4:4/2`, `PS292=6/2:2/3`, `PS059=11/15:6/4`|
|PS261|`PS196=2/0:0/0`, `PS099_b=3/4:5/0`|`PS234=14/7:2/6`, `PS047_a=115/197:58/54[M]`, `PS047_b=173/191:57/96[F]`, `PS196=3/5:5/5[M]`, `PS261=34/46:34/32[M]`, `PS099_b=4/2:6/12`, `LAL156_a=0/2:0/1`, `LAL138=1/0:0/0`, `PS292=5/4:1/4[F]`, `CB3746=48/71:31/80`, `PS059=0/4:8/8[M]`|
|PS099_b|`PS234=87/93:73/60`, `PS047_a=245/194:153/115[F]`, `PS047_b=447/396:232/176[F]`, `PS196=599/603:432/344`, `PS261=18/20:14/12`, `PS099_b=29/41:47/26`, `PS292=20/27:18/15[M]`, `CB3746=0/1:0/0`, `PS059=0/1:0/0`|`PS047_a=0/0:0/1`, `PS047_b=0/0:1/0`, `PS196=1/7:5/0`|
|WEDPN16_d|`LAL138=184/165:33/50[F]`|`PS234=0/0:0/1`, `PS261=12/8:1/1[M]`, `WEDPN16_d=25/23:17/25[F]`, `LAL156_a=359/361:247/360[F]`, `LAL138=482/513:114/217[F]`, `PS292=1/0:0/0`, `CB3746=3/0:0/0`|
|LAL156_a|`CB3746=129/117:91/82`|`WEDPN16_d=0/3:1/4`, `LAL138=4/6:0/6`|
|LAL138|`PS234=0/0:0/1`, `PS047_a=0/0:0/1`, `PS047_b=0/1:0/1`, `PS261=0/0:0/1`, `WEDPN16_d=942/902:521/499`, `LAL156_a=0/3:1/1[M]`, `LAL138=3/13:3/1`, `CB3746=8/1:5/2`, `PS059=0/0:0/2`|`PS196=1/0:0/0`, `WEDPN16_d=2/1:2/1`, `LAL156_a=0/4:6/4`|
|PS292|`PS196=2/1:0/1`, `PS099_b=1/1:1/0[F]`|`PS234=0/0:1/0`, `PS047_a=1/2:3/0`, `PS047_b=23/44:24/25[M]`, `PS196=140/105:90/104[M]`, `PS261=39/72:13/16[M]`, `PS099_b=9/6:5/2`, `WEDPN16_d=1/0:0/0`, `PS292=27/24:11/20[F]`, `PS059=21/12:9/6`|
|CB3746|`LAL156_a=3/0:0/0`, `LAL138=0/0:0/1`|`PS234=174/174:185/171`, `PS047_b=0/1:0/0`, `PS261=7/13:9/14`, `WEDPN16_d=22/14:3/16`, `CB3746=1/1:0/0`|
|PS059|`PS196=0/1:2/0`, `LAL156_a=0/1:0/0`, `LAL138=1/0:0/0`|`PS234=0/0:2/0`, `PS047_a=2/1:0/1`, `PS047_b=0/1:0/0`, `PS196=1/1:1/1`, `PS099_b=1/0:1/1[M]`, `WEDPN16_d=0/1:0/1`, `CB3746=0/0:1/0`, `PS059=15/12:9/7`, `DNa02=476/522:220/290[F]`|
|AMMC012|`PS234=109/62:82/97[M]`, `PS047_a=0/1:0/0`, `PS261=123/98:79/62`, `WEDPN16_d=11/19:17/4`, `LAL156_a=1/0:0/0`, `CB3746=0/1:2/0`|`PS261=2/10:8/1`, `CB3746=3/6:0/0`|
|PS322|`PS019=602/553:408/313[F]`|`PS019=0/1:0/1`|
|PS019|-|`PS059=701/668:464/539`|

Female-only brake flags are marginal **408/313** for CB0564→PS019 and **220/290** for PS059→DNa02. Crossing PS196→PS059 is near even in both maps. Male PS196_a (331/306) and female PS196a (293/290) each carry most of that link in their map. The table below pairs same-letter PS196 subtypes provisionally. Same-side PS234 input also favors this pairing (71/84 male, 35/44 female onto the a subtype, zero onto b). Subtype flags depend on this pairing.

|Source|Crossing targets (LR/RL)|Same-side targets (LL/RR)|
|---|---|---|
|PS234|-|`PS196_a=71/84:35/44`|
|PS047_a|`PS196_a=2/2:0/0`, `PS196_b=0/2:0/0`|`PS196_a=492/485:424/525`, `PS196_b=50/88:65/78[M]`|
|PS047_b|`PS196_a=6/9:11/12[M]`, `PS196_b=16/27:9/9[M]`|`PS196_a=662/605:470/538`, `PS196_b=185/217:176/169`|
|PS196_a|`PS047_a=1/2:0/2`, `PS196_a=0/1:0/0`, `PS196_b=1/0:0/0`, `PS261=0/0:3/0`, `PS099_b=72/68:121/122`, `WEDPN16_d=288/421:231/280[M]`, `LAL138=0/2:0/0`, `CB3746=0/0:2/0`, `PS059=331/306:293/290`|`PS234=1/0:0/0`, `PS047_a=0/1:0/1`, `PS047_b=3/0:1/1[M]`, `PS196_b=3/4:1/0`, `PS099_b=0/0:2/0`, `PS292=0/1:0/0`|
|PS196_b|`PS047_a=4/0:0/0`, `PS047_b=2/3:3/3[M]`, `PS196_a=1/4:0/1`, `PS196_b=6/11:11/3`, `PS261=16/49:10/12[M]`, `PS099_b=162/159:320/247`, `WEDPN16_d=65/86:30/32[M]`, `PS292=2/2:0/1[F]`, `PS059=16/13:3/5[F]`|`PS047_a=0/0:2/0`, `PS047_b=0/4:4/1`, `PS196_a=12/3:3/3[M]`, `PS261=3/3:0/2[F]`, `PS099_b=1/4:2/2[M]`, `PS292=6/1:2/3`, `PS059=11/15:6/4`|
|PS261|`PS196_b=2/0:0/0`|`PS196_a=3/3:2/1[F]`, `PS196_b=0/2:3/4`|
|PS099_b|`PS196_a=368/392:260/180[F]`, `PS196_b=231/211:172/164`|`PS196_a=1/1:0/0`, `PS196_b=0/6:5/0`|
|LAL138|-|`PS196_b=1/0:0/0`|
|PS292|`PS196_b=2/1:0/1`|`PS196_a=4/3:4/3`, `PS196_b=136/102:86/101[M]`|
|PS059|`PS196_a=0/1:1/0`, `PS196_b=0/0:1/0`|`PS196_a=0/1:1/1[M]`, `PS196_b=1/0:0/0`|

## Saved resting counts

Spikes are summed across cells on each side, mean(SD). Female `flywire-sides/level-{0.044,0.17}/all_counts.npz`, `none`, n=16, seeds 145–160, 2 s, wind off and 8 Hz receptor baseline. The two levels have identical counts. `female-lean/type_lr_none.csv` summarizes level 0.044. Male `walkmode-entry/w{1,2}`, `off|as_is`, n=12, seeds 157–168, 4 s, odor 0.044 and walking-mode drive. The male comparisons come from [the loop trace](../../../docs/tracks/mirror-loop-trace.md). PS322 in `walkmode-groups` was 11.17(5.91)/1.08(1.00), n=12, seeds 145–156, 4 s.

|Male type|Female L/R|Female L-R|Male L/R|
|---|---|---|---|
|AMMC012|0.00(0.00)/0.00(0.00)|0.00(0.00)|0.00(0.00)/0.00(0.00)|
|PS234|0.00(0.00)/0.00(0.00)|0.00(0.00)|0.00(0.00)/0.00(0.00)|
|PS047_a|0.00(0.00)/0.00(0.00)|0.00(0.00)|0.17(0.39)/0.08(0.29)|
|PS047_b|0.00(0.00)/0.00(0.00)|0.00(0.00)|2.33(2.99)/6.83(7.80)|
|PS196|0.00(0.00)/0.00(0.00)|0.00(0.00)|9.17(12.21)/27.42(27.08)|
|PS261|0.00(0.00)/0.00(0.00)|0.00(0.00)|14.58(17.52)/11.58(13.90)|
|PS099_b|0.00(0.00)/0.00(0.00)|0.00(0.00)|9.67(9.97)/4.92(6.47)|
|WEDPN16_d|0.00(0.00)/0.00(0.00)|0.00(0.00)|17.33(17.41)/2.50(3.40)|
|LAL156_a|0.00(0.00)/0.00(0.00)|0.00(0.00)|19.67(18.98)/13.75(14.82)|
|LAL138|0.00(0.00)/0.00(0.00)|0.00(0.00)|20.58(20.01)/19.58(20.90)|
|PS292|0.00(0.00)/0.00(0.00)|0.00(0.00)|0.00(0.00)/0.83(0.83)|
|CB3746|0.00(0.00)/0.00(0.00)|0.00(0.00)|1.00(1.71)/2.33(3.03)|
|PS322|0.00(0.00)/0.00(0.00)|0.00(0.00)|22.25(22.45)/2.67(3.80)|
|PS019|0.12(0.50)/0.00(0.00)|0.12(0.50)|45.92(44.17)/5.75(7.97)|
|PS059|0.19(0.54)/0.00(0.00)|0.19(0.54)|92.00(88.14)/48.92(54.21)|
|DNa02|51.25(2.38)/32.75(2.62)|18.50(3.72)|65.75(18.83)/58.17(17.13)|

Neither female PS196 subtype fired. CB0564 also stayed silent. PS019 and PS059 produced two and three left-side spikes across all 16 trials, respectively, with zero on the right. This is near silence on both sides, with no sizeable resting imbalance like the male pattern. Female DNa02’s paired L−R mean was 18.50 spikes (SD 3.72).

## What it cannot show

These recordings cannot isolate the map from odor, walking-mode drive, seeds or trial duration. One reconstruction per map cannot distinguish sex, individual variation and tracing. The female recordings contain no wind stimulus to assess loop recruitment or the brake’s effect.

## Rerun from the repo root

```powershell
$env:PYTHONPATH = 'src'
& .venv/Scripts/python.exe -B scripts/female_loop_check.py --ps196-details
& .venv/Scripts/python.exe -B scripts/female_loop_check_rest.py
```
