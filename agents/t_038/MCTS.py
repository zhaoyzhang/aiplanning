from Azul.azul_model import *
from Azul.azul_model import AzulGameRule as GameRule

import time
import copy
import random

NUM_PLAYERS = 2
GAME_RULE = GameRule(NUM_PLAYERS)

class Node:

    def __init__(self, state, parent):
        self.state = state
        self.children = []
        self.parent = parent

    def ExpandChildren(self, moves=None):
        opponent_id = 1 - self.state.player_id

        if moves is None:
            moves = GAME_RULE.getLegalActions(self.state.game_state, self.state.player_id)
        # Reduce the num of moves, do more iteration on the meaningful moves
        moves = _simplyMoves(moves)
        for move in moves:
            # Get the next game_state: deep copy the current game_state and then execute the move.
            next_gs = copy.deepcopy(self.state.game_state)
            GAME_RULE.generateSuccessor(next_gs, move, self.state.player_id)
            # Add the new node to its children
            self.children.append(Node(State(opponent_id, next_gs, move), self))

class State:

    def __init__(self, player_id, game_state, pre_move):
        self.pre_move = pre_move
        self.player_id = player_id
        self.game_state = game_state
        self.visited_count = 0
        # Record sum of win scores for all players
        self.win_scores_sum = [0, 0]


def CalculateFutureReward(game_state, player_id):
    player_state = game_state.agents[player_id]
    return _CalculateFutureBonus(game_state, player_id) - _CalculateFuturePenalty(player_state)


def _CalculateFuturePenalty(player_state):
    future_penalty = sum([1 for i in range(1, 5) if player_state.lines_number[i] > 0])
    future_penalty += 1.5 if player_state.lines_number[3] == 1 else 0
    future_penalty += 0.5 if player_state.lines_number[3] == 2 else 0
    future_penalty += 2 if player_state.lines_number[4] == 1 else 0
    future_penalty += 1 if player_state.lines_number[4] == 2 else 0
    return future_penalty



def _CalculateFutureBonus(game_state, player_id):
    future_bonus = 0
    player_state = game_state.agents[player_id]
    # Only consider cols and sets
    cols = player_state.GetCompletedColumns()
    sets = player_state.GetCompletedSets()
    bonus = (cols * player_state.COL_BONUS) + (sets * player_state.SET_BONUS)

    if game_state.next_first_agent == player_id:
        future_bonus += 1
    future_bonus += bonus
    return future_bonus


def _simplyMoves(moves):
    ans = []
    for move in moves:
        if len(moves) > 50:
            # Not allow picking one tile to fourth and fifth line at the beginning
            if move[2].pattern_line_dest > 2 and move[2].num_to_pattern_line == 1:
                continue
        if len(moves) > 30:
            # Not allow picking all the thing to the floor_line at the beginning
            if move[2].num_to_floor_line == move[2].number:
                continue
        ans.append(move)
    return ans

class MonteCarloTreeSearch:

    def __init__(self, player_id, game_state, moves, time_limit, mab, discount_factor):
        self.moves = moves
        self.player_id = player_id
        self.time_limit = time_limit
        self.mab = mab
        self.discount_factor = discount_factor
        # Initial tree
        self.root = Node(State(player_id, game_state, None), None)
        # Here we expand the root directly to prevent empty selection
        self.root.ExpandChildren(moves)

    def FindNextMove(self, first_q_func, second_q_func):
        begin_time = time.time()
        while time.time() - begin_time < self.time_limit:
            expand_node = self.Selection(self.root, first_q_func)
            child = expand_node
            if expand_node.state.visited_count > 1 and expand_node.state.game_state.TilesRemaining() is True:
                children = self.Expansion(expand_node)
                # It may not have children. Also, for the first time, it would not expand its children.
                if len(children) > 0:
                    child = self.Choose(children)
            # Simulation
            rewards, move_count = self.Simulation(child)
            # Back propagation, backup both our reward and our opponent's reward (Self training)
            self.Backup(child, rewards, move_count, self.discount_factor)
        # Find the best move with the highest win score
        # Choose the move that can bring the max Q value
        best_child = self._ChooseBestChildWithTieBreaker(self.root.children, first_q_func, second_q_func)
        return best_child.state.pre_move

    def Selection(self, root, q_func):
        node = root
        while len(node.children) > 0:
            node = self.mab.FindBestChildNode(node, q_func)
        return node

    @staticmethod
    def Expansion(node):
        node.ExpandChildren()
        return node.children

    @staticmethod
    def Choose(children):
        # TODO: can be improve using some costless method to avoid Impossible choice
        return random.choice(children)

    @staticmethod
    def Simulation(child):
        # Deep copy first to avoid change the game_state in the node
        gs_copy = copy.deepcopy(child.state.game_state)
        current_player_id = child.state.player_id
        move_count = 0
        while gs_copy.TilesRemaining():
            # Update move
            moves = GAME_RULE.getLegalActions(gs_copy, current_player_id)
            selected = MonteCarloTreeSearch._NaiveMoveSelected(moves)
            GAME_RULE.generateSuccessor(gs_copy, selected, current_player_id)
            # Change to the opponent
            current_player_id = 1 - current_player_id
            move_count += 1
        # TODO: reward can be change to improve
        reward0 = gs_copy.agents[0].ScoreRound()[0] + CalculateFutureReward(gs_copy, 0)
        reward1 = gs_copy.agents[1].ScoreRound()[0] + CalculateFutureReward(gs_copy, 1)
        return [reward0, reward1], move_count

    @staticmethod
    def Backup(node, rewards, move_count, discount_factor):
        # Get the rewards after discount
        real_rewards = [reward * (discount_factor ** move_count) for reward in rewards]
        # Back propagation
        p_node = node
        while p_node is not None:
            # Increase the visited count
            p_node.state.visited_count += 1
            # Instead change the win score directly, add it into it.
            p_node.state.win_scores_sum[0] += real_rewards[0]
            p_node.state.win_scores_sum[1] += real_rewards[1]
            p_node = p_node.parent

    @staticmethod
    def _NaiveMoveSelected(moves):
        most_to_line = -1
        corr_to_floor = 0
        best_moves = []
        for mid, fid, tgrab in moves:
            if most_to_line == -1:
                best_moves.append((mid, fid, tgrab))
                most_to_line = tgrab.num_to_pattern_line
                corr_to_floor = tgrab.num_to_floor_line
            elif tgrab.num_to_pattern_line > most_to_line:
                best_moves.clear()
                best_moves.append((mid, fid, tgrab))
                most_to_line = tgrab.num_to_pattern_line
                corr_to_floor = tgrab.num_to_floor_line
            elif tgrab.num_to_pattern_line == most_to_line:
                if tgrab.num_to_floor_line < corr_to_floor:
                    best_moves.clear()
                    best_moves.append((mid, fid, tgrab))
                    most_to_line = tgrab.num_to_pattern_line
                    corr_to_floor = tgrab.num_to_floor_line
                elif tgrab.num_to_floor_line == corr_to_floor:
                    best_moves.append((mid, fid, tgrab))
        return random.choice(best_moves)

    @staticmethod
    def _ChooseBestChildWithTieBreaker(children, first_q_func, second_q_func):
        best_child = None
        max_first_q_value = float('-inf')
        best_second_q_value = float('-inf')

        for child in children:
            first_q_value = first_q_func(child)
            if first_q_value > max_first_q_value or (first_q_value == max_first_q_value and second_q_func(child) > best_second_q_value):
                best_child = child
                max_first_q_value = first_q_value
                best_second_q_value = second_q_func(child)

        if best_child is None:
            return None

        _, _, best_tgrab = best_child.state.pre_move

        for child in children:
            curr_tgrab = child.state.pre_move[2]
            if first_q_func(child) == max_first_q_value and second_q_func(child) == best_second_q_value:
                if curr_tgrab.num_to_pattern_line > best_tgrab.num_to_pattern_line or (curr_tgrab.num_to_pattern_line == best_tgrab.num_to_pattern_line and curr_tgrab.num_to_floor_line < best_tgrab.num_to_floor_line):
                    best_child = child
                    _, _, best_tgrab = child.state.pre_move

        return best_child


class EpsGreedy:
    def __init__(self, epsilon):
        self.epsilon = epsilon

    def FindBestChildNode(self, node, q_func):
        if random.random() > self.epsilon:
            # if rand() > epsilon, exploit
            max_q_value = float('-inf')
            best_child = None
            for child in node.children:
                if child.state.visited_count == 0:
                    return child
                else:
                    tmp = q_func(child)
                    if tmp > max_q_value:
                        max_q_value = tmp
                        best_child = child
            return best_child
        else:
            # if rand() < epsilon, explore
            return random.choice(node.children)


def AverageQfunc(node):
    if node.state.visited_count == 0:
        return 0
    father_id = 1 - node.state.player_id
    return node.state.win_scores_sum[father_id] / node.state.visited_count


def AggressiveQfunc(node):
    if node.state.visited_count == 0:
        return 0
    father_id = 1 - node.state.player_id
    child_id = node.state.player_id
    return (node.state.win_scores_sum[father_id] - node.state.win_scores_sum[child_id]) / node.state.visited_count


class myAgent(Agent):
    def __init__(self, _id):
        super().__init__(_id)
        # Initialize the Multi-armed bandit algorithm
        self.mab = EpsGreedy(0.05)

    def SelectAction(self, moves, game_state):
        # No need to think if only one move is provided
        if len(moves) == 1:
            return moves[0]
        # Reduce the number of moves, to get more iteration
        mcts = MonteCarloTreeSearch(self.id, game_state, moves, 0.9, self.mab, 1)
        return mcts.FindNextMove(AverageQfunc, AggressiveQfunc)