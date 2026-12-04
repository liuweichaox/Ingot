"""Explicit DAG assumptions and classical backdoor identification.

Graph structure is supplied by the researcher, never inferred from correlations.
"""
from dataclasses import dataclass
from itertools import combinations
from collections import deque

@dataclass(frozen=True,slots=True)
class DAG:
    nodes: tuple[str,...]
    edges: tuple[tuple[str,str],...]
    observed: tuple[str,...]

    def __post_init__(self):
        nodes=set(self.nodes)
        if not nodes or len(nodes)!=len(self.nodes) or any(not isinstance(n,str) or not n.strip() for n in nodes):
            raise ValueError("Graph nodes must be unique nonempty names")
        if len(set(self.observed))!=len(self.observed) or not set(self.observed)<=nodes:
            raise ValueError("Invalid observed nodes")
        if len(set(self.edges))!=len(self.edges) or any(a==b or a not in nodes or b not in nodes for a,b in self.edges):
            raise ValueError("Invalid graph edges")
        incoming={n:0 for n in nodes}
        for a,b in self.edges:
            incoming[b]+=1
        q=deque(n for n in nodes if incoming[n]==0)
        visited=0
        while q:
            a=q.popleft()
            visited+=1
            for x,b in self.edges:
                if x==a:
                    incoming[b]-=1
                    if incoming[b]==0:
                        q.append(b)
        if visited!=len(nodes):
            raise ValueError("Causal graph contains a directed cycle")

    def descendants(self,node):
        found=set()
        frontier=[node]
        while frontier:
            x=frontier.pop()
            for a,b in self.edges:
                if a==x and b not in found:
                    found.add(b)
                    frontier.append(b)
        return found

def separated(nodes,edges,x,y,conditioned):
    """D-separation via ancestral moral graph and reachability."""
    ancestors={x,y,*conditioned}
    changed=True
    while changed:
        old=len(ancestors)
        ancestors.update(a for a,b in edges if b in ancestors)
        changed=len(ancestors)!=old
    adjacency={n:set() for n in ancestors}
    for b in ancestors:
        parents=[a for a,c in edges if c==b and a in ancestors]
        for a in parents:
            adjacency[a].add(b)
            adjacency[b].add(a)
        for a,c in combinations(parents,2):
            adjacency[a].add(c)
            adjacency[c].add(a)
    visited=set(conditioned)
    q=[x]
    while q:
        a=q.pop()
        if a==y:
            return False
        if a not in visited:
            visited.add(a)
            q.extend(adjacency[a]-visited)
    return True

def check_backdoor(graph,treatment,outcome,controls):
    controls=tuple(controls)
    if treatment==outcome or not {treatment,outcome}<=set(graph.observed):
        raise ValueError("Distinct observed treatment and outcome required")
    if len(set(controls))!=len(controls) or not set(controls)<=set(graph.observed)-{treatment,outcome}:
        raise ValueError("Invalid adjustment variables")
    if set(controls)&graph.descendants(treatment):
        return False,"adjustment_contains_treatment_descendant"
    backdoor=tuple((a,b) for a,b in graph.edges if a!=treatment)
    if not separated(graph.nodes,backdoor,treatment,outcome,controls):
        return False,"open_backdoor_path"
    return True,"backdoor_criterion_satisfied_under_supplied_graph"

def identify(graph,treatment,outcome,limit=12):
    if treatment==outcome or not {treatment,outcome}<=set(graph.observed):
        raise ValueError("Distinct observed treatment and outcome required")
    candidates=sorted(set(graph.observed)-{treatment,outcome}-graph.descendants(treatment))
    if len(candidates)>limit:
        raise ValueError("Adjustment search exceeds bounded candidate count; supply explicit controls")
    for k in range(len(candidates)+1):
        for subset in combinations(candidates,k):
            ok,_=check_backdoor(graph,treatment,outcome,subset)
            if ok:
                return subset
    return None
