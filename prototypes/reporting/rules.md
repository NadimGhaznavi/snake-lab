Snake Lab 4.x game and action contract for the E1 worker

Coordinates start at (0,0) in the upper left. X increases right, Y down.
The initial head is at (max(width // 2, initial_snake_length - 1), height // 2)
facing east, with the remaining segments extending left. One stationary
food item is sampled uniformly from unoccupied cells. Eating immediately
adds a segment and a point. Filling the board wins. Otherwise food is
resampled. Moving into the departing tail is legal on a non-growing move.

Each attempted move increments a cumulative episode counter. If it exceeds
game.max_moves_multiplier times the pre-move length, max_moves ends the
episode before collision or food handling. The terminal attempt counts.
Food increases the limit without resetting the counter.

The model sees a rolling CPU float32 history, oldest first, padded initially
by repeating the first observation. The latest frame is the current state.
E1 custom modules receive [batch, training.sequence_length, 24]. Each
frame contains these zero-based features.

0–2   Immediate body collision for relative left, straight, right.
3–5   Immediate wall collision in the same order.
6–9   Heading west, east, north, south.
10–13 Food west, east, north, south of the head, independently.
14–15 Food in the same column, same row.
16–22 Seven big-endian bits of length, saturated at 127.
23    max(0, 1 - move_count / move_limit). Other fields are binary.

The highest model output wins, first index on ties. 0 turns left,
1 continues straight, 2 turns right. Ordinary epsilon bypasses inference
(model_action and model_output are null). EpsilonNice may override the
suggestion with another safe action. action_source describes the executed
action. Moves contain pre-action geometry, heading vector, observation
and remaining budget, with post-action reward, score, outcome and terminal
flag. Score counts food. Reward follows the recorded configuration.

Join simulations to episodes by simulation_id. Episodes use one-based
episode numbers and their own derived seeds. Join moves or replay_batches
on simulation_id and episode. Check episodes.traced and simulations.replay_observed
before interpreting missing rows. Null loss can mean no training. Artifacts
are canonical JSON reports in consecutive parts from zero. Configurations,
summaries, observations, geometry and outputs are JSON text in SQL.
