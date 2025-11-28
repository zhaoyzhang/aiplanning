import copy
import random
import math
import pickle
import os.path
from Azul.azul_model import AzulGameRule as GameRule
NUM_PLAYERS = 2
GRID_SIZE = 5
#  row:3, column:3
CENTRE = 2

class myAgent():
    def __init__(self, _id):
        self.id = _id # Agent needs to remember its own id.
        self.game_rule = GameRule(2)

        self.alpha = 0.01  # learning rate
        self.gamma = 0.5  # gamma factor
        self.GRID_SIZE = GRID_SIZE
        self.train_model = False
        self.weights = {}  # weight vector for every feature

    def extract_features(self, game_state, action):
        #next_game_state = self.game_rule.generateSuccessor(game_state, action, self.id)
        current_state = game_state.agents[self.id]
        state = copy.deepcopy(game_state)
        next_state = self.game_rule.generateSuccessor(state, action, self.id)
        line_dest = action[2].pattern_line_dest
        curr_agent_state = game_state.agents[self.id]
        next_agent_state = next_state.agents[self.id]
        colour = action[2].tile_type
        curr_grid_state = curr_agent_state.grid_state
        next_grid_state = next_agent_state.grid_state
        column = int(curr_agent_state.grid_scheme[line_dest][colour])
        floor_panalty = [0,1,2,4,6,8,11,14,17,20,23,26,29,32,35]
        on_floor = len(curr_agent_state.floor_tiles)

        to_pattern = action[2].num_to_pattern_line
        panalty_to_floor = floor_panalty[action[2].num_to_floor_line + on_floor]

        # Add heuristic value when the action forms a new line
        already_col = False
        new_col = 0
        if curr_agent_state.lines_number[line_dest] == line_dest + 1:
            already_col = True
        if next_agent_state.lines_number[line_dest] == line_dest + 1 and not already_col:
            new_col = 1

        # Add penalty on empty space
        next_tile = next_agent_state.lines_tile[line_dest]
        curr_tile = curr_agent_state.lines_tile[line_dest]
        tile_left = next_tile - curr_tile
        
        # distance to centre
        distance = math.sqrt( (line_dest - CENTRE)**2 + (column - CENTRE)**2 )

        # Score when it tends to form a vertical
        almost_ver = 0
        same_col = 0
        for row in range(self.GRID_SIZE):
            same_col += curr_grid_state[row][column]
        if same_col == 4:
            almost_ver = 1

        # Score when completing a vertical
        already_ver = 0
        same_col = 0
        for row in range(self.GRID_SIZE):
            same_col += next_grid_state[row][column]
        if same_col == 5:
            already_ver = 1

        # Score when there is a neighbor on the wall
        neighbor = 0
        for row_change in [-1,1]:
            neighbor_row = line_dest + row_change
            if neighbor_row in range(GRID_SIZE):
                for col_change in [-1,1]:
                    neighbor_col = column + col_change
                    if neighbor_col in range(GRID_SIZE):
                        neighbor += curr_grid_state[neighbor_row][neighbor_col]

        # Score when almost completing a color
        almost_color =1
        finished_colour = 0
        for row in range(5):
            col_column = int(curr_agent_state.grid_scheme[row][colour])
            finished_colour += curr_grid_state[row][col_column]
        if finished_colour == 4:
            almost_color =1

        finished_colour = 0
        complete_color = 0
        for row in range(5):
            col_column = int(next_agent_state.grid_scheme[row][colour])
            finished_colour += next_grid_state[row][col_column]
        if finished_colour == 5:
            complete_color = 1
        return {
            'to_pattern': to_pattern,
            'panalty_to_floor': panalty_to_floor,
            'new_col': new_col,
            'left_space': tile_left,
            'distace': distance,
            'almost_ver': almost_ver,
            'already_ver':already_ver,
            'num_neighbor': neighbor,
            'almost_color': almost_color,
            'complete_color': complete_color
        }

    def get_q_value(self, state, action):
        if isinstance(action,str):
            return 0
        features = self.extract_features(state, action)
        sum = 0
        for feature, f_value in features.items():
            sum += self.weights.get(feature, 0) * f_value
        return sum


    def update_weight_vector(self, current_state, selected_action, next_state, reward):
        next_step_actions = self.game_rule.getLegalActions(next_state, self.id)
        next_step_q_values = [self.get_q_value(next_state, action) for action in next_step_actions]
        
        if len(next_step_q_values) == 0:
            max_q_value_next_step = 0
        else:
            max_q_value_next_step = max(next_step_q_values)

        prediction_error = reward + self.gamma * max_q_value_next_step - self.get_q_value(current_state, selected_action)
        selected_action_features = self.extract_features(current_state, selected_action)
        
        for feature_name, feature_value in selected_action_features.items():
            current_weight = self.weights.get(feature_name, 0)  # act non-greedy or state-action have no value
            self.weights[feature_name] = current_weight + self.alpha * prediction_error * feature_value


    def best_action(self, state):
        legalActions = self.game_rule.getLegalActions(state, self.id)

        # calculate q-value for each action
        actions_q_values = [(a, self.get_q_value(state, a)) for a in legalActions]

        # get best choice
        if not actions_q_values:
            return None

        # choose the action with the highest q-value
        best_action, _ = max(actions_q_values, key=lambda x: x[1])

        return best_action


    def SelectAction(self, actions, game_state):
        if os.path.isfile("weights.pkl"):
            with open("weights.pkl", 'rb') as f:
                self.weights = pickle.load(f)
        if not self.train_model:
            return self.best_action(game_state)
        else:
            # select action
            action = None
            random_number = random.random()
            if random_number < 0.2:
                action = random.choice(self.game_rule.getLegalActions(game_state, self.id))
            else:
                action = self.best_action(game_state)
            # execute action
            new_state = self.game_rule.generateSuccessor(copy.deepcopy(game_state), action, self.id)
            reward = CalculateReward(self, game_state)
            
            # update weight vector
            self.update_weight_vector(game_state, action, new_state, reward)
            round_num = (4 - len(game_state.bag) // 20) 
            if round_num == 4 and len(actions) <= 4:
                with open("weights.pkl", 'wb') as f:
                    pickle.dump(self.weights, f)
            return action


def CalculateReward(self, game_state):
    next_state = copy.deepcopy(game_state)
    state = copy.deepcopy(game_state)
    next_state = self.game_rule.generateSuccessor(state, "ENDROUND", self.id)
    oppo = 0
    if self.id  == 0:
        oppo = 1
    return (self.game_rule.calScore(next_state, self.id) - self.game_rule.calScore(game_state, self.id)) - \
        (self.game_rule.calScore(next_state, oppo) - self.game_rule.calScore(game_state, oppo))
