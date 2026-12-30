# ゲームの街のもとになった地図データ / Map data behind the town of the game

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [Overture Maps Foundation](https://overturemaps.org/)。このフォルダのデータは [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/) で提供します。

This folder is made available under the Open Database License (ODbL) 1.0.

**このフォルダだけの条件です。** ゲーム本体のプログラム、3Dモデル、絵、音には及びません。 / **These terms are for this folder only.** They do not cover the program, 3D models, pictures and sounds of the game.

- `shops.txt`: お店や公共の建物の種類、階数、道。店名は入れていません / kinds of shops and public buildings, floors, streets (no names of shops)
- `kamakura.json`: 名所の位置と江ノ電の線路 / famous places and the Enoden railway line
- `build_city.py`, `build_map.py`: Overture Maps のデータから、街の範囲・建物・道・海岸を選んで変える手順 / how the buildings, streets and coast were taken from Overture Maps and changed
- `shops.py`: OpenStreetMap から `shops.txt` を作る手順 / makes `shops.txt` from OpenStreetMap
- `rework.py`, `rework_changes.py`: あとから変えた建物の輪郭 / outlines of buildings changed later

位置は高徳院の大仏(北緯35.3168482、東経139.5357212)からの距離(メートル)です。 / Positions are metres from the Great Buddha at 35.3168482 N, 139.5357212 E.

元のデータ / Original data: https://www.openstreetmap.org/ , https://docs.overturemaps.org/getting-data/

## 元のデータと変えたところ / Source and changes

- 元のデータの版: OpenStreetMap は2026年12月30日に取得。Overture Maps はリリース 2026-12-16.0(2026年12月26日に取得。buildings、transportation、base、places)。 / Version: OpenStreetMap was taken on 30 December 2026. Overture Maps is release 2026-12-16.0, taken on 26 December 2026 (buildings, transportation, base, places).
- 変えたところ: 高徳院から鶴岡八幡宮、由比ヶ浜までの範囲だけを取り出し、緯度・経度をメートルに直し、建物・道・水辺の形をゲーム用に簡単にし、一部の建物の輪郭を描き直し、店名を除きました。 / Changes: cut to the area between Kotoku-in, Tsurugaoka Hachimangu and Yuigahama; degrees turned into metres; buildings, streets and water made simpler for the game; some outlines drawn again; names of shops removed.
- `build_city.py` と `rework.py` が読みこむ `landmarks.py` は、名所の3Dモデルを作るプログラムで、地図データを変えるものではないため、入れていません。 / `landmarks.py`, which `build_city.py` and `rework.py` read, only builds the 3D models of famous places and does not change the map data, so it is not included.
