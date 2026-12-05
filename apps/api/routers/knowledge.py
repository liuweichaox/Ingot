"""knowledge resource routes."""
from apps.api.services import knowledge as kb
from .projects import get_project
from fastapi import APIRouter, HTTPException
from apps.api import state

router = APIRouter()

@router.get("/api/projects/{key}/knowledge")
def get_knowledge(key: str):
    get_project(key)
    with state.store.connection() as db:
        return kb.view(kb.current(db,key))

@router.post("/api/projects/{key}/knowledge/claims")
def add_knowledge(key: str, request: kb.Entry):
    get_project(key)
    try:
        return kb.change(state.store,key,request)
    except RuntimeError as error:
        raise HTTPException(409,str(error)) from error
    except ValueError as error:
        raise HTTPException(422,str(error)) from error

@router.post("/api/projects/{key}/knowledge/reviews")
def review_knowledge(key: str, request: kb.ReviewEntry):
    return add_knowledge(key,request)

@router.post("/api/projects/{key}/knowledge/search")
def search_knowledge(key: str, request: kb.Search):
    get_project(key)
    try:
        with state.store.connection() as db:
            return kb.retrieve(kb.current(db,key),request.query)
    except ValueError as error:
        raise HTTPException(422,str(error)) from error
