import math

from Azul.azul_model import *
from Azul.azul_model import AzulGameRule as GameRule

import time
from copy import deepcopy
import random

NUM_PLAYERS = 2
GAME_RULE = GameRule(NUM_PLAYERS)
THINKTIME = 0.9


class Node:

    def __init__(self, state, parent):
        self.state = state
        self.children = []
        self.parent = parent

    def expand(self, actions=None):
        opponent_id = 1 - self.state.player_id

        if actions is None:
            actions = GAME_RULE.getLegalActions(self.state.game_state, self.state.player_id)

        for move in actions:
            next_game_state = copy.deepcopy(self.state.game_state)
            GAME_RULE.generateSuccessor(next_game_state, move, self.state.player_id)
            self.children.append(Node(State(opponent_id, next_game_state, move), self))


class State:

    def __init__(self, player_id, game_state, pre_action):
        self.pre_action = pre_action
        self.player_id = player_id
        self.game_state = game_state
        self.visited_count = 0
        self.win_scores_sum = [0, 0]


def Utility(game_state, player_id):
    return GAME_RULE.calScore(game_state, player_id) - GAME_RULE.calScore(game_state, 1 - player_id)


def uct(node):
    if node.state.visited_count == 0:
        return 0
    father_id = 1 - node.state.player_id
    return node.state.win_scores_sum[father_id] / node.state.visited_count + math.sqrt(
        2 * math.log(node.parent.state.visited_count) / node.state.visited_count)


def chooseBestChild(node):
    max_val = float('-inf')
    best_child = None
    for child in node.children:
        if child.state.visited_count == 0:
            return child
        else:
            tmp = uct(child)
            if tmp > max_val:
                max_val = tmp
                best_child = child
    return best_child


class MCTS:

    def __init__(self, player_id, actions, game_state,  time_limit):
        self.moves = actions
        self.player_id = player_id
        self.time_limit = time_limit
        # Initial tree
        self.root = Node(State(player_id, game_state, None), None)
        # Here we expand the root directly to prevent empty selection
        self.root.expand(actions)

    def selectAction(self):
        begin_time = time.time()
        while time.time() - begin_time < self.time_limit:
            child = self.selectNode(self.root)
            if child.state.visited_count > 1 and child.state.game_state.TilesRemaining():
                children = self.expand(child)
                # It may not have children or root doesn't have child for the first time
                if len(children) > 0:
                    child = random.choice(children)
            # simulate
            rewards = self.simulate(child)
            # back propagate
            self.backpropagate(child, rewards)
        best_child = chooseBestChild(self.root)
        return best_child.state.pre_action

    def selectNode(self, root):
        node = root
        while len(node.children) > 0:
            node = chooseBestChild(node)
        return node

    @staticmethod
    def expand(node):
        node.expand()
        return node.children

    @staticmethod
    def simulate(child):
        gamestate_copy = deepcopy(child.state.game_state)
        current_player_id = child.state.player_id
        while gamestate_copy.TilesRemaining():
            actions = GAME_RULE.getLegalActions(gamestate_copy, current_player_id)
            action = random.choice(actions)
            GAME_RULE.generateSuccessor(gamestate_copy, action, current_player_id)
            # Change to the opponent
            current_player_id = 1 - current_player_id
        reward0 = gamestate_copy.agents[0].ScoreRound()[0] + Utility(gamestate_copy, 0)
        reward1 = gamestate_copy.agents[1].ScoreRound()[0] + Utility(gamestate_copy, 1)
        return [reward0, reward1]

    @staticmethod
    def backpropagate(node, rewards):
        # Back propagation
        temp_node = node
        while temp_node is not None:
            temp_node.state.visited_count += 1
            temp_node.state.win_scores_sum[0] += rewards[0]
            temp_node.state.win_scores_sum[1] += rewards[1]
            temp_node = temp_node.parent


class myAgent():
    def __init__(self, _id):
        self.id = _id

    def SelectAction(self, actions, game_state):
        if len(actions) == 1:
            return actions[0]
        mcts = MCTS(self.id, actions,game_state,  THINKTIME)
        return mcts.selectAction()
