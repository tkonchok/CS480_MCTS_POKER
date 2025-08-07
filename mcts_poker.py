import random
import math
from collections import Counter
from itertools import combinations


class Card:
    rank_order = '23456789TJQKA'
    suit_order = 'CDHS'

    def __init__(self, rank, suit):
        self.rank = rank.upper()
        self.suit = suit.upper()

    def __repr__(self):
        return f"{self.rank}{self.suit}"

    def __eq__(self, other):
        return self.rank == other.rank and self.suit == other.suit

    def __hash__(self):
        return hash((self.rank, self.suit))

    def value(self):
        return Card.rank_order.index(self.rank)

class Deck:
    def __init__(self):
        self.cards = [Card(rank, suit) for rank in Card.rank_order for suit in Card.suit_order]
        random.shuffle(self.cards)

    def draw(self, n=1):
        drawn = self.cards[:n]
        self.cards = self.cards[n:]
        return drawn if n > 1 else drawn[0]

    def remove(self, card):
        self.cards = [c for c in self.cards if c != card]

    def remove_many(self, cards):
        self.cards = [c for c in self.cards if c not in cards]

    def reset(self):
        self.__init__()

    def __len__(self):
        return len(self.cards)

    def __repr__(self):
        return f"Deck({len(self.cards)} cards)"


class Node:
    def __init__(self, state, parent=None):
        self.state = state #using dictionary to represnt game state
        self.parent = parent
        self.children = []
        self.visits = 0
        self.wins = 0
        self.untried_actions = []

    def ucb1(self, c = math.sqrt(2)):
        if self.visits == 0:
            return float('inf')
        avg_win = self.wins / self.visits
        exploration = c * math.sqrt(math.log(self.parent.visits) / self.visits)
        return avg_win + exploration

    def expand(self, legal_actions):
        action = legal_actions.pop()
        child_state = self.state.copy()
        child_state.update(action)
        child = Node(child_state, parent=self)
        self.children.append(child)
        return child

    def best_child(self):
        best = self.children[0]
        best_score = best.ucb1()
        for child in self.children[1:]:
            score = child.ucb1()
            if score > best_score:
                best = child
                best_score = score
        return best

    def is_terminal(self):
        return len(self.state.get('river', [])) == 1


def mcts(root, iterations=1000):
    for _ in range(iterations):
        node = root

        # Selection
        while node.children and not node.untried_actions:
            node = node.best_child()

        # Expansion
        if node.untried_actions:
            node = node.expand(node.untried_actions)

        # Simulation
        result = rollout(node)

        # Backpropagation
        while node:
            node.visits += 1
            node.wins += result
            node = node.parent

#maps card ranks to integer values for comparison
rank_value = {r: i for i, r in enumerate(Card.rank_order)}


#some helper functions
def get_ranks_suits(cards):
    #splitting list of cards into two lists: ranks and suits
    return [card.rank for card in cards], [card.suit for card in cards]

def is_flush(suits):
    #return True if any suit appears 5 or more times
    return any(suits.count(suit) >= 5 for suit in suits)

def get_flush_suit(suits):
    #return the suit that appears at least 5 times for flush detection
    for suit in suits:
        if suits.count(suit) >= 5:
            return suit
    return None

def get_rank_counts(ranks):
    #count how many times each rank appears
    return Counter(ranks)

def get_straight(ranks):
    #detect if straight
    unique = sorted(set([rank_value[r] for r in ranks]), reverse = True)
    if 12 in unique:
        unique.append(-1) #handles Ace as low card in 5-high straight
    for i in range(len(unique) - 4):
        if unique[i] - unique[i + 4] == 4:
            return unique[i] #return the high card of the straight
    return None


def evaluate_hand(cards):
    #extract all the ranks and suits from the list of 7 cards
    ranks, suits = get_ranks_suits(cards)
    
    #count how many times each rank appears
    rank_counts = get_rank_counts(ranks)

    #check if we have a flush
    flush = is_flush(suits)

    #check if we have a straight
    straight_high = get_straight(ranks)

    #if there's a flush, get the suit that forms the flush
    flush_suit = get_flush_suit(suits)

    #get all cards that belong to the flush suit
    flush_cards = [card for card in cards if card.suit == flush_suit] if flush_suit else []
    
    #straight flush
    if flush and len(flush_cards) >= 5:
        flush_ranks = [card.rank for card in flush_cards]
        sf_high = get_straight(flush_ranks)
        if sf_high is not None:
            return (9, [sf_high])
        
    #four of a kind
    for rank, count in rank_counts.items():
        if count == 4:
            kicker = max([rank_value[r] for r in ranks if r != rank])
            return (8, [rank_value[rank], kicker])
        
    #fullhouse
    #find all ranks that appear 3+ or 2+ times
    trips = [r for r in rank_counts if rank_counts[r] >= 3]
    pairs = [r for r in rank_counts if rank_counts[r] >= 2]

    if len(trips) >= 1 and len(pairs) >= 2:
        trips_val = max([rank_value[r] for r in trips])
        pair_val = max([rank_value[r] for r in pairs if rank_value[r] != trips_val])
        return (7, [trips_val, pair_val])
    elif len(trips) >= 1 and len(pairs) >= 1:
        trips_val = rank_value[trips[0]]
        pair_options = [r for r in pairs if r != trips[0]]
        if pair_options:
            pair_val = rank_value[pair_options[0]]
            return (7, [trips_val, pair_val])
    #flush
    if flush:
        flush_ranks = sorted([rank_value[card.rank] for card in flush_cards], reverse=True)[:5]
        return (6, flush_ranks)
    
    #straight
    if straight_high is not None:
        return (5, [straight_high])
    
    #three of a kind
    for rank, count in rank_counts.items():
        if count == 3:
            kickers = sorted([rank_value[r] for r in ranks if r != rank], reverse=True)[:2]
            return (4, [rank_value[rank]] + kickers)
    #two pair
    if len(pairs) >= 2:
        top2 = sorted([rank_value[r] for r in pairs], reverse=True)[:2]
        kicker = max([rank_value[r] for r in ranks if rank_value[r] not in top2])
        return (3, top2 + [kicker])
    #one pair
    if len(pairs) == 1:
        pair_val = rank_value[pairs[0]]
        kickers = sorted([rank_value[r] for r in ranks if r != pairs[0]], reverse=True)[:3]
        return (2, [pair_val] + kickers)
    #high card
    high = sorted([rank_value[r] for r in ranks], reverse=True)[:5]
    return (1, high)


def rollout(node):
    #copying all known cards used so far
    used = node.state['hole'][:] #our hole card
    used += node.state.get('opp', []) #opponents (maybe empty)
    used += node.state.get('flop', []) #3 cards flopped
    used += node.state.get('turn', []) #turn card
    used += node.state.get('river', []) #river card

    deck = Deck()
    deck.remove_many(used)
    
    #if opponent's hole cards are unknown, draw 2 random ones
    opp = node.state.get('opp') or deck.draw(2)

    #if flop not yet dealt, draw 3 cards from the deck
    flop = node.state.get('flop') or deck.draw(3)

    #if turn not yet dealt, draw 1 card
    turn = node.state.get('turn') or [deck.draw(1)]
    
    #if river not dealt yet draw 1
    river = node.state.get('river') or [deck.draw(1)]
    
    #creating full 7card hands for both players
    my_hand = node.state['hole'] + flop + turn + river
    opp_hand = opp + flop + turn + river

    #evaluating
    my_score, my_kickers = evaluate_hand(my_hand)
    opp_score, opp_kickers = evaluate_hand(opp_hand)
    
    if my_score > opp_score:
        return 1 # we win
    elif my_score < opp_score:
        return 0 # we loose
    else:
        #tie breaking kicker card
        return 1 if my_kickers > opp_kickers else 0


def estimate_win_prob(hole_cards, simulations=1000):
    root_state = {
        'hole': hole_cards,
        'opp': [], # opponent's hand is unknown
        'flop': [], #no board cards dealt
        'turn': [],
        'river': []
    }

    root = Node(root_state) #creating root node mcts

    deck = Deck()
    deck.remove_many(hole_cards) #removing our cards from the deck
    
    #generating all possible 3 card combination for oppents hans
    all_opp_hands = list(combinations(deck.cards, 2))
    random.shuffle(all_opp_hands)

    #shuffle them for randomness
    root.untried_actions = [{'opp': list(combo)} for combo in all_opp_hands[:1000]]
    
    #run mcts simulations to explore the game tree
    mcts(root, iterations=simulations)
    
    #compute winrate as wins/visits
    win_rate = root.wins / root.visits if root.visits > 0 else 0
    return win_rate


if __name__ == "__main__":
    hole = [Card("A", "H"), Card("K", "D")]
    winrate = estimate_win_prob(hole, simulations=1000)
    print(f"Estimated win rate for {hole}: {winrate:.4f}")
