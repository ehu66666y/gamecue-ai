# Independent synthetic dialogue set

Each row describes a separate moment. The catalogue gives the available objects and interactions at that moment. No preparation, timing, inventory or queue logic is needed. The player speaks to the named helper. Incidental details explain why someone might ask or stop. They do not add selectable items. Neither language is a line-by-line translation.

The first scene is a patio gardening game. A helper tends individual pots, including turning one to expose another side, watering soil, or misting leaves. In the laundry game each item is a separate piece waiting for the chosen treatment. In the moving game the helper carries furniture or equipment outside, labels it, takes it apart, or wraps it for the trip. At the lunch counter, dishes are ready to go to a table or receive another finishing step. A dish can only be packed if it has a suitable to-go container.

A shared bare noun can belong to multiple objects. Specific names refer to one, for instance rose colors, shirt patterns, towel sizes, chair materials or kinds of soup. A bare group name does not choose between eligible objects. The operation in an offer supplies no object. A correction supersedes an earlier choice. A withdrawal leaves no task. Descriptions, reminiscences and changes of subject carry no new request. For each follow-up, the last input field is the preceding request. Its intended pair is in seeds.json at the same row index. There is no history from another row.

## Geometry

All positions are in meters. The helper is at (0, 0), the player is at (player x, 0) and both face forward along positive z. Positive x is to their right. The two distances are Euclidean. Horizontal is signed x relative to the helper and alignment is the cosine with the helper's forward direction. A reference to the far left or right selects the respective extreme x. A request for the closest to me uses the player and closest to you uses the helper.

- patio, player x = -2.6. pink_rose (-3.8, 4), jasmine (0, 3.95), mint (-3, 1.6), yellow_rose (4.1, 2.5), fern (0.5, 1.1), basil (-5, 2).
- washroom, player x = 2.4. jeans (3.8, 2.4), blue_shirt (0, 3.4), dish_towel (-0.8, 0.95), bath_towel (-3.5, 1.8), pillowcase (-2.2, 2.95), striped_shirt (2.7, 0.9).
- moving_day, player x = -2.1. floor_lamp (-3.3, 3.9), cane_chair (2.5, 3.3), speaker (-2.5, 1.1), mirror (3.6, 2.4), desk (-4.8, 2.2), oak_chair (0.55, 0.8).
- lunch_rush, player x = 1.55. rice (2.95, 1.5), salad (-2, 1.35), tomato (1.8, 0.65), mash (-2.8, 1), steak (-0.3, 0.62), onion (0, 1.8).
