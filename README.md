# First 1,000 car owners

> **Where does an app meet its first 1,000 users?** 78 stops over 20 weekends. Turnout matters more than the place.

**Where could a new car-owner app meet its first 1,000 users in Bengaluru, and what has to be true for that to work?**

A go-to-market planner built on real map data, with a page you can drive.

### [▶ Open the stall](https://harshpaswanpro.github.io/first-1000-car-owners/) · [Open the full map](https://harshpaswanpro.github.io/first-1000-car-owners/tool/)

[![A striped stall between apartment towers, with cars waiting in line](assets/yard.jpg)](https://harshpaswanpro.github.io/first-1000-car-owners/)

A weekend stall between real apartment towers. Choose two improvements and see how many stops you save. The numbers come from the full tool behind it:

[![Driving the route through Bengaluru](assets/drive.gif)](https://harshpaswanpro.github.io/first-1000-car-owners/tool/)

Click a glowing apartment cluster to drive there, or switch on autopilot and watch the odometer count to 1,000. The full tool is one file, [`docs/tool/index.html`](docs/tool/index.html), so it also works offline.

## The idea

An app that checks service bills is most useful when a bill arrives. But a car visits a service centre about 1.3 times a year (a figure from [carq.ai](https://carq.ai), which calls it directional). So in any given week only **about 1 owner in 40** has a bill coming.

Most owners do have an **old** bill. So the plan is a weekend stall at large apartment complexes with one request: *bring your last service bill and we will check it for free.*

## What I found

With my starting guesses (4 in 100 car owners bring a bill, 70% of them sign up):

| Question | Answer |
|---|---|
| How long would one team take? | **78 stops over 20 weekends**, 643 km of driving |
| Does choosing the stops help? | Yes. Biggest clusters first needs at least 72 stops; picking at random needs about 116 |
| What matters most? | **Turnout.** Going from 4% to 8% cuts the fewest stops from **72 to 33** |
| Does checking bills faster help? | Barely. Halving the time per bill saves 2 stops |
| Can it fail? | Yes. At 2% turnout, stalls alone never reach 1,000 |

![Fewest stops by turnout](assets/turnout.png)

**So the first weekend should test the invitation, not the stall.** Try two messages in residents' groups, count who turns up, and add teams only if turnout gets close to 8%.

When every guess is drawn at random from a wide range (2,000 runs), the middle result is 67 stops. One run in ten needs 30 or fewer, and 15% never reach 1,000. The order of stops is much more certain than the number of weekends.

![The route](assets/route.png)

## What is real and what is guessed

| Real | Guessed (change them in [`config.yml`](config.yml) or on the page) |
|---|---|
| Roads, lakes, buildings and floor counts from OpenStreetMap: 14,487 places | 4 flats per floor. The 24 tall blocks with both figures mapped have a middle value of 3.9, but vary a lot |
| 1.3 services a year, published by CarQ | 0.5 cars per flat |
| | Turnout, sign-ups, referrals and minutes per bill |

**Limits**

- Only blocks with a mapped height of 8 floors or more are counted, so many real complexes are missing. Blocks without a height are left out, not guessed.
- Hostels and low-income housing are removed by name, because few residents own cars. Unnamed ones can slip through.
- Garages are not used. Only 153 are mapped in the whole city, which is clearly too few.
- Distances ignore one-way streets, and stops that share a junction show 0 km.
- Permission from residents' associations and parking are not modelled. Both could change the route.
- Nobody has run these stalls. This is a plan to test, not a forecast.

## How it works

1. `homes.py` checks the places file, keeps tall blocks and groups them into clusters about 550 m wide.
2. `roads.py` turns the road lines into a network of 3,436 junctions and finds the shortest way between them.
3. `plan.py` picks one weekend at a time: always the group of nearby clusters expected to bring the most users. A stall can only check 36 bills, so a huge complex does not count without limit.
4. `plan.py` also compares the plan with random picking and tests 2,000 combinations of guesses.
5. `site.py` writes the page. The browser uses the same rules, so moving a slider plans the route again.

## Run it

```
pip install -e ".[dev]"
firstusers run
pytest
```

`firstusers run` takes under a minute and rebuilds everything:

| File | What it holds |
|---|---|
| [`results/stops.csv`](results/stops.csv) | The stop list: weekend, cluster, estimated cars, distance and users |
| [`results/summary.json`](results/summary.json) | Every number in this README |
| `results/simulation.csv` | The 2,000 runs |
| `docs/tool/index.html` | The page |

With Docker: `docker build -t firstusers . && docker run firstusers`

The tests cover the data checks, road network, planning rules, simulation and the finished page. One of them fails if the published results stop matching the code.

## Credits

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. Details are in [`data/README.md`](data/README.md). Code: [MIT](LICENSE).

An independent project, not connected to CarQ.

**[See all my projects](https://harshpaswanpro.github.io/)** in one room.

## The 3D place

The entrance page is written with three.js. Its code is in `web/`. Build it with `npm install && npm run build`.
