import time, random
from Azul.azul_model import AzulGameRule as GameRule
from copy import deepcopy
from collections import deque

THINKTIME = 0.8
NUM_PLAYERS = 2
DEPTH = 3


class myAgent():
    def __init__(self, _id, depth=DEPTH):
        self.id = _id
        self.depth = DEPTH
        self.game_rule = GameRule(NUM_PLAYERS)

    def SelectAction(self, actions, rootstate):
        bestAction = self.AlphaBetaSearch(deepcopy(rootstate))
        return bestAction

    def Utility(self, state):
        my_score = self.game_rule.calScore(state, self.id) + state.agents[self.id].ScoreRound()[0]
        opponent_score = self.game_rule.calScore(state, 1 - self.id) + state.agents[1 - self.id].ScoreRound()[0]
        return my_score - opponent_score

    def AlphaBetaSearch(self, state):
        alpha = float('-inf')
        beta = float('inf')
        bestAction = None
        begin_time = time.time()
        for action in self.game_rule.getLegalActions(state, self.id):
            child_state = self.game_rule.generateSuccessor(deepcopy(state), action, self.id)
            v, _ = self.MinValue(child_state, self.depth - 1, alpha, beta)
            if v > alpha:
                alpha = v
                bestAction = action
            bestAction = action if bestAction is None else bestAction
            if time.time() - begin_time >= THINKTIME:
                return bestAction
        return bestAction

    def MaxValue(self, state, depth, alpha, beta):
        if depth == 0:
            return self.Utility(state), None
        optimal_action = None
        for action in self.game_rule.getLegalActions(state, self.id):
            child_state = self.game_rule.generateSuccessor(deepcopy(state), action, self.id)
            alpha, _ = self.MinValue(deepcopy(child_state), depth - 1, alpha, beta)
            if alpha >= beta:
                return alpha, action
            optimal_action = action if optimal_action is None else optimal_action
        return alpha, optimal_action

    def MinValue(self, state, depth, alpha, beta):
        if depth == 0:
            return self.Utility(state), None
        optimal_action = None
        for action in self.game_rule.getLegalActions(state, 1 - self.id):
            child_state = self.game_rule.generateSuccessor(deepcopy(state), action, 1 - self.id)
            beta, _ = self.MaxValue(deepcopy(child_state), depth - 1, alpha, beta)
            if beta <= alpha:
                return beta, action
            optimal_action = action if optimal_action is None else optimal_action
        return beta, optimal_action
