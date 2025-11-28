from template import Agent
import random
from Azul.azul_model import AzulGameRule as GameRule
import copy
import Azul.azul_utils as utils
import numpy
import math
NUM_PLAYERS = 2
GRID_SIZE = 5
#  row:3, column:3
CENTRE = 2
# Currently, it's impossible to exceed the time limit.
THINKTIME   = 0.9

class myAgent(Agent):
    def __init__(self, _id):
        self.id = _id
        self.game_rule = GameRule(NUM_PLAYERS)
        self.GRID_SIZE = GRID_SIZE

    def calculate_heuristic(self, action, game_state):
        current_state = game_state.agents[self.id]
        state = copy.deepcopy(game_state)
        next_state = self.game_rule.generateSuccessor(state, action, self.id)
        score_multiplier = 1
        penalty_multiplier = 1.5
        line_dest = action[2].pattern_line_dest
        curr_agent_state = game_state.agents[self.id]
        next_agent_state = next_state.agents[self.id]
        colour = action[2].tile_type
        curr_grid_state = curr_agent_state.grid_state
        next_grid_state = next_agent_state.grid_state
        column = int(curr_agent_state.grid_scheme[line_dest][colour])
        floor_panalty = [0,1,2,4,6,8,11,14,17,20,23,26,29,32,35]
        on_floor = len(curr_agent_state.floor_tiles)

        # Get heuristic value when the tile is in the line, lost heuristic value when the tile put to the floor
        heuristic = action[2].num_to_pattern_line * score_multiplier * 1.5 - 2 * penalty_multiplier * floor_panalty[action[2].num_to_floor_line + on_floor]

        # Let it tend to complete the line.
        #heuristic += current_state.lines_number[line_dest]*score_multiplier*0.5

        # Add heuristic value when the action forms a new line
        already_com = 0
        if curr_agent_state.lines_number[line_dest] == line_dest + 1:
            already_com = True
        if next_agent_state.lines_number[line_dest] == line_dest + 1 and not already_com:
            heuristic += 9.5 * score_multiplier

        """
        # Add penalty on empty space
        next_tile = next_agent_state.lines_tile[line_dest]
        curr_tile = curr_agent_state.lines_tile[line_dest]
        tile_left = next_tile - curr_tile
        if line_dest == 4:
            heuristic -= tile_left*penalty_multiplier*0.5
        """
        

        # Add penalty on the distance to center column 3.
        #col_distance = abs(column - CENTRE)
        #heuristic -= (col_distance**2) * penalty_multiplier * 1
        distance = math.sqrt( (line_dest - CENTRE)**2 + (column - CENTRE)**2 )
        heuristic -= distance * penalty_multiplier * 2
        
        # Score when it tends to form a column
        same_col = 0
        for row in range(self.GRID_SIZE):
            same_col += curr_grid_state[row][column]
        if same_col == 4:
            heuristic += score_multiplier*(5-line_dest)*0.1
        """
        # Score when completing a column
        same_col = 0
        for row in range(self.GRID_SIZE):
            same_col += next_grid_state[row][column]
        if same_col == 5:
            heuristic += score_multiplier*2
        """
        # Score when there is a neighbor on the wall
        
        for row_change in [-1,1]:
            neighbor_row = line_dest + row_change
            if neighbor_row in range(GRID_SIZE):
                for col_change in [-1,1]:
                    neighbor_col = column + col_change
                    if neighbor_col in range(GRID_SIZE):
                        heuristic += curr_grid_state[neighbor_row][neighbor_col]*score_multiplier*0.025
        
        """
        for row_change in [-1,1]:
            neighbor_row = line_dest + row_change
            if neighbor_row in range(GRID_SIZE):
                heuristic += curr_grid_state[neighbor_row][column]*score_multiplier*0.0005
        for col_change in [-1,1]:
            neighbor_col = column + col_change
            if neighbor_col in range(GRID_SIZE):
                heuristic += curr_grid_state[line_dest][neighbor_col]*score_multiplier*0.0005
        """
        
        # Score when colour is done
        finished_colour = 0
        for row in range(5):
            col_column = int(curr_agent_state.grid_scheme[row][colour])
            finished_colour += curr_grid_state[row][col_column]
        if finished_colour == 4:
            heuristic += score_multiplier * (5-line_dest)*0.001
        """
        finished_colour = 0
        for row in range(5):
            col_column = int(next_agent_state.grid_scheme[row][colour])
            finished_colour += next_grid_state[row][col_column]
        if finished_colour == 5:
            #heuristic += max(score_multiplier * 10 - penalty_multiplier * 3 * action[2].num_to_floor_line, 0)
            heuristic += score_multiplier * 0.5
        """
        return heuristic
        

    def SelectAction(self, actions, game_state):
        best_choice = None
        max_heuristic = float('-inf')

        if self.id == 0:
            oppo_id = 1
        else:
            oppo_id = 0
        oppo = copy.deepcopy(self)
        oppo.id = oppo_id
        oppo_actions = self.game_rule.getLegalActions(game_state, oppo.id)

        diff = 0
        oppo_best = random.choice(oppo_actions)
        max_oppo = float('-inf')
        for action in oppo_actions:
            if not isinstance(action, str):
                heuristic = oppo.calculate_heuristic(action, game_state)
                
                # Remain the action with the highest heuristic value
                if heuristic > max_oppo:
                    if len(oppo_actions) >= 2:
                        diff = heuristic - max_oppo
                    oppo_best = action
                    max_oppo = heuristic

        floor_panalty = [0,1,2,4,6,8,11,14,17,20,23,26,29,32,35]
        to_floor = floor_panalty[oppo_best[2].num_to_floor_line]
        
        for action in actions:
            if not isinstance(action, str):
                heuristic = self.calculate_heuristic(action, game_state)
                if len(actions) <= 18:
                    if action[0] == oppo_best[0] and action[1] == oppo_best[1] and action[2].tile_type == oppo_best[2].tile_type:
                        heuristic += diff

                # Remain the action with the highest heuristic value
                if heuristic > max_heuristic:
                    best_choice = action
                    max_heuristic = heuristic
        
        if best_choice is None:
            return random.choice(actions)
        
        return best_choice
