from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_notifications(
    request: Request,
    db: Session,
):

    query = db.query(models.Notifications)

    notifications_all = query.all()
    notifications_all = (
        [new_data.to_dict() for new_data in notifications_all]
        if notifications_all
        else notifications_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_all": notifications_all},
    }
    return res


async def get_notifications_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Notifications)
    query = query.filter(and_(models.Notifications.id == id))

    notifications_one = query.first()

    notifications_one = (
        (
            notifications_one.to_dict()
            if hasattr(notifications_one, "to_dict")
            else vars(notifications_one)
        )
        if notifications_one
        else notifications_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_one": notifications_one},
    }
    return res


async def post_notifications(
    request: Request,
    db: Session,
    raw_data: schemas.PostNotifications,
):
    recipient_id: Union[int, float] = raw_data.recipient_id
    sender_id: Union[int, float] = raw_data.sender_id
    type: str = raw_data.type
    payload: str = raw_data.payload
    is_read: Union[int, float] = raw_data.is_read
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "type": type,
        "is_read": is_read,
        "payload": payload,
        "sender_id": sender_id,
        "recipient_id": recipient_id,
        "created_at_dt": created_at_dt,
    }
    new_notifications = models.Notifications(**record_to_be_added)
    db.add(new_notifications)
    db.commit()
    db.refresh(new_notifications)
    notifications_inserted_record = new_notifications.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_inserted_record": notifications_inserted_record},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """s7DOpOVUTnKefS352uY3FXWXuDL0HvGYW6mG8VJFyOU="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_textcasts(
    request: Request,
    db: Session,
):

    query = db.query(models.Textcasts)

    textcasts_all = query.all()
    textcasts_all = (
        [new_data.to_dict() for new_data in textcasts_all]
        if textcasts_all
        else textcasts_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"textcasts_all": textcasts_all},
    }
    return res


async def get_textcasts_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Textcasts)
    query = query.filter(and_(models.Textcasts.id == id))

    textcasts_one = query.first()

    textcasts_one = (
        (
            textcasts_one.to_dict()
            if hasattr(textcasts_one, "to_dict")
            else vars(textcasts_one)
        )
        if textcasts_one
        else textcasts_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"textcasts_one": textcasts_one},
    }
    return res


async def get_profiles(
    request: Request,
    db: Session,
):

    query = db.query(models.Profiles)

    profiles_all = query.all()
    profiles_all = (
        [new_data.to_dict() for new_data in profiles_all]
        if profiles_all
        else profiles_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_all": profiles_all},
    }
    return res


async def get_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))

    profiles_one = query.first()

    profiles_one = (
        (
            profiles_one.to_dict()
            if hasattr(profiles_one, "to_dict")
            else vars(profiles_one)
        )
        if profiles_one
        else profiles_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_one": profiles_one},
    }
    return res


async def post_profiles(
    request: Request,
    db: Session,
    raw_data: schemas.PostProfiles,
):
    user_id: Union[int, float] = raw_data.user_id
    username: str = raw_data.username
    display_name: str = raw_data.display_name
    bio: str = raw_data.bio
    profile_theme: str = raw_data.profile_theme
    avatar_url: str = raw_data.avatar_url
    cover_image_url: str = raw_data.cover_image_url
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "bio": bio,
        "user_id": user_id,
        "username": username,
        "avatar_url": avatar_url,
        "display_name": display_name,
        "created_at_dt": created_at_dt,
        "profile_theme": profile_theme,
        "updated_at_dt": updated_at_dt,
        "cover_image_url": cover_image_url,
    }
    new_profiles = models.Profiles(**record_to_be_added)
    db.add(new_profiles)
    db.commit()
    db.refresh(new_profiles)
    profiles_inserted_record = new_profiles.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_inserted_record": profiles_inserted_record},
    }
    return res


async def put_profiles_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutProfilesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    username: str = raw_data.username
    display_name: str = raw_data.display_name
    bio: str = raw_data.bio
    profile_theme: str = raw_data.profile_theme
    avatar_url: str = raw_data.avatar_url
    cover_image_url: str = raw_data.cover_image_url
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))
    profiles_edited_record = query.first()

    if profiles_edited_record:
        for key, value in {
            "id": id,
            "bio": bio,
            "user_id": user_id,
            "username": username,
            "avatar_url": avatar_url,
            "display_name": display_name,
            "created_at_dt": created_at_dt,
            "profile_theme": profile_theme,
            "updated_at_dt": updated_at_dt,
            "cover_image_url": cover_image_url,
        }.items():
            setattr(profiles_edited_record, key, value)

        db.commit()

        db.refresh(profiles_edited_record)

        profiles_edited_record = (
            profiles_edited_record.to_dict()
            if hasattr(profiles_edited_record, "to_dict")
            else vars(profiles_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_edited_record": profiles_edited_record},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """s7DOpOVUTnKefS352uY3FXWXuDL0HvGYW6mG8VJFyOU="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_comments(
    request: Request,
    db: Session,
):

    query = db.query(models.Comments)

    comments_all = query.all()
    comments_all = (
        [new_data.to_dict() for new_data in comments_all]
        if comments_all
        else comments_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"comments_all": comments_all},
    }
    return res


async def get_comments_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Comments)
    query = query.filter(and_(models.Comments.id == id))

    comments_one = query.first()

    comments_one = (
        (
            comments_one.to_dict()
            if hasattr(comments_one, "to_dict")
            else vars(comments_one)
        )
        if comments_one
        else comments_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"comments_one": comments_one},
    }
    return res


async def post_comments(
    request: Request,
    db: Session,
    raw_data: schemas.PostComments,
):
    textcast_id: Union[int, float] = raw_data.textcast_id
    author_id: Union[int, float] = raw_data.author_id
    parent_comment_id: Union[int, float] = raw_data.parent_comment_id
    body: str = raw_data.body
    reaction_counts: str = raw_data.reaction_counts
    is_pinned: Union[int, float] = raw_data.is_pinned
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "body": body,
        "author_id": author_id,
        "is_pinned": is_pinned,
        "textcast_id": textcast_id,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "reaction_counts": reaction_counts,
        "parent_comment_id": parent_comment_id,
    }
    new_comments = models.Comments(**record_to_be_added)
    db.add(new_comments)
    db.commit()
    db.refresh(new_comments)
    comments_inserted_record = new_comments.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"comments_inserted_record": comments_inserted_record},
    }
    return res


async def put_comments_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutCommentsId,
):
    id: str = raw_data.id
    textcast_id: Union[int, float] = raw_data.textcast_id
    author_id: Union[int, float] = raw_data.author_id
    parent_comment_id: Union[int, float] = raw_data.parent_comment_id
    body: str = raw_data.body
    reaction_counts: str = raw_data.reaction_counts
    is_pinned: Union[int, float] = raw_data.is_pinned
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.Comments)
    query = query.filter(and_(models.Comments.id == id))
    comments_edited_record = query.first()

    if comments_edited_record:
        for key, value in {
            "id": id,
            "body": body,
            "author_id": author_id,
            "is_pinned": is_pinned,
            "textcast_id": textcast_id,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "reaction_counts": reaction_counts,
            "parent_comment_id": parent_comment_id,
        }.items():
            setattr(comments_edited_record, key, value)

        db.commit()

        db.refresh(comments_edited_record)

        comments_edited_record = (
            comments_edited_record.to_dict()
            if hasattr(comments_edited_record, "to_dict")
            else vars(comments_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"comments_edited_record": comments_edited_record},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJub3RtYXl0YXlsb3JAZ21haWwuY29tIiwgInVzZXJfaWQiOiAiOGM3Zjc4OTFiZTE3NDUwNmFlYzM4Mzc3NzgwN2YyOTIiLCAib3JnX2lkIjogIk5BIiwgInN0YXRlIjogInNpZ251cCIsICJyb2xlX25hbWUiOiAiTkEiLCAicm9sZV9pZCI6ICJOQSIsICJwbGFuX2lkIjogIjEwMSIsICJhY2NvdW50X3ZlcmlmaWVkIjogIjEiLCAiYWNjb3VudF9zdGF0dXMiOiAiMCIsICJ1c2VyX25hbWUiOiAiUCFFbnRlcnRhaW5tZW50IiwgInNpZ251cF9xdWVzdGlvbiI6IDMsICJ0b2tlbl9saW1pdCI6IG51bGwsICJ0b2tlbl90eXBlIjogImFjY2VzcyIsICJleHAiOiAxNzg1MDUxMzY1LCAiZXhwaXJ5X3RpbWUiOiAxNzg1MDUxMzY1fSPdTfoX7L56msxQpCPVvWkBmvAUukKq74LIraSliZKZB4OeBykoOVwZYeohK7nngDhC47O5LeAhfjwVCAfGTgE",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_3084135085fb40a0b9dd8a0be25a2a19",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_follows(
    request: Request,
    db: Session,
):

    query = db.query(models.Follows)

    follows_all = query.all()
    follows_all = (
        [new_data.to_dict() for new_data in follows_all] if follows_all else follows_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"follows_all": follows_all},
    }
    return res


async def get_follows_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Follows)
    query = query.filter(and_(models.Follows.id == id))

    follows_one = query.first()

    follows_one = (
        (
            follows_one.to_dict()
            if hasattr(follows_one, "to_dict")
            else vars(follows_one)
        )
        if follows_one
        else follows_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"follows_one": follows_one},
    }
    return res


async def get_collections(
    request: Request,
    db: Session,
):

    query = db.query(models.Collections)

    collections_all = query.all()
    collections_all = (
        [new_data.to_dict() for new_data in collections_all]
        if collections_all
        else collections_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"collections_all": collections_all},
    }
    return res


async def get_collections_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Collections)
    query = query.filter(and_(models.Collections.id == id))

    collections_one = query.first()

    collections_one = (
        (
            collections_one.to_dict()
            if hasattr(collections_one, "to_dict")
            else vars(collections_one)
        )
        if collections_one
        else collections_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"collections_one": collections_one},
    }
    return res


async def post_collections(
    request: Request,
    db: Session,
    raw_data: schemas.PostCollections,
):
    owner_id: Union[int, float] = raw_data.owner_id
    name: str = raw_data.name
    description: str = raw_data.description
    is_public: Union[int, float] = raw_data.is_public
    cover_image_url: str = raw_data.cover_image_url
    collection_items: str = raw_data.collection_items
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "name": name,
        "owner_id": owner_id,
        "is_public": is_public,
        "description": description,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "cover_image_url": cover_image_url,
        "collection_items": collection_items,
    }
    new_collections = models.Collections(**record_to_be_added)
    db.add(new_collections)
    db.commit()
    db.refresh(new_collections)
    collections_inserted_record = new_collections.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"collections_inserted_record": collections_inserted_record},
    }
    return res


async def delete_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        profiles_deleted = record_to_delete.to_dict()
    else:
        profiles_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_deleted": profiles_deleted},
    }
    return res


async def post_follows(
    request: Request,
    db: Session,
    raw_data: schemas.PostFollows,
):
    follower_id: Union[int, float] = raw_data.follower_id
    followee_id: Union[int, float] = raw_data.followee_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "followee_id": followee_id,
        "follower_id": follower_id,
        "created_at_dt": created_at_dt,
    }
    new_follows = models.Follows(**record_to_be_added)
    db.add(new_follows)
    db.commit()
    db.refresh(new_follows)
    follows_inserted_record = new_follows.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"follows_inserted_record": follows_inserted_record},
    }
    return res


async def put_follows_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutFollowsId,
):
    id: str = raw_data.id
    follower_id: Union[int, float] = raw_data.follower_id
    followee_id: Union[int, float] = raw_data.followee_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Follows)
    query = query.filter(and_(models.Follows.id == id))
    follows_edited_record = query.first()

    if follows_edited_record:
        for key, value in {
            "id": id,
            "followee_id": followee_id,
            "follower_id": follower_id,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(follows_edited_record, key, value)

        db.commit()

        db.refresh(follows_edited_record)

        follows_edited_record = (
            follows_edited_record.to_dict()
            if hasattr(follows_edited_record, "to_dict")
            else vars(follows_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"follows_edited_record": follows_edited_record},
    }
    return res


async def delete_follows_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Follows)
    query = query.filter(and_(models.Follows.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        follows_deleted = record_to_delete.to_dict()
    else:
        follows_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"follows_deleted": follows_deleted},
    }
    return res


async def post_textcasts(
    request: Request,
    db: Session,
    raw_data: schemas.PostTextcasts,
):
    author_id: Union[int, float] = raw_data.author_id
    title: str = raw_data.title
    subtitle: str = raw_data.subtitle
    cover_image_url: str = raw_data.cover_image_url
    content_blocks: str = raw_data.content_blocks
    layout_template: str = raw_data.layout_template
    background_texture: str = raw_data.background_texture
    accent_color: str = raw_data.accent_color
    genre_tags: str = raw_data.genre_tags
    mood_tags: str = raw_data.mood_tags
    status: str = raw_data.status
    read_time_minutes: Union[int, float] = raw_data.read_time_minutes
    published_at_dt: str = convert_to_datetime(raw_data.published_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "title": title,
        "status": status,
        "subtitle": subtitle,
        "author_id": author_id,
        "mood_tags": mood_tags,
        "genre_tags": genre_tags,
        "accent_color": accent_color,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "content_blocks": content_blocks,
        "cover_image_url": cover_image_url,
        "layout_template": layout_template,
        "published_at_dt": published_at_dt,
        "read_time_minutes": read_time_minutes,
        "background_texture": background_texture,
    }
    new_textcasts = models.Textcasts(**record_to_be_added)
    db.add(new_textcasts)
    db.commit()
    db.refresh(new_textcasts)
    textcasts_inserted_record = new_textcasts.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"textcasts_inserted_record": textcasts_inserted_record},
    }
    return res


async def put_textcasts_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutTextcastsId,
):
    id: str = raw_data.id
    author_id: Union[int, float] = raw_data.author_id
    title: str = raw_data.title
    subtitle: str = raw_data.subtitle
    cover_image_url: str = raw_data.cover_image_url
    content_blocks: str = raw_data.content_blocks
    layout_template: str = raw_data.layout_template
    background_texture: str = raw_data.background_texture
    accent_color: str = raw_data.accent_color
    genre_tags: str = raw_data.genre_tags
    mood_tags: str = raw_data.mood_tags
    status: str = raw_data.status
    read_time_minutes: Union[int, float] = raw_data.read_time_minutes
    published_at_dt: str = convert_to_datetime(raw_data.published_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.Textcasts)
    query = query.filter(and_(models.Textcasts.id == id))
    textcasts_edited_record = query.first()

    if textcasts_edited_record:
        for key, value in {
            "id": id,
            "title": title,
            "status": status,
            "subtitle": subtitle,
            "author_id": author_id,
            "mood_tags": mood_tags,
            "genre_tags": genre_tags,
            "accent_color": accent_color,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "content_blocks": content_blocks,
            "cover_image_url": cover_image_url,
            "layout_template": layout_template,
            "published_at_dt": published_at_dt,
            "read_time_minutes": read_time_minutes,
            "background_texture": background_texture,
        }.items():
            setattr(textcasts_edited_record, key, value)

        db.commit()

        db.refresh(textcasts_edited_record)

        textcasts_edited_record = (
            textcasts_edited_record.to_dict()
            if hasattr(textcasts_edited_record, "to_dict")
            else vars(textcasts_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"textcasts_edited_record": textcasts_edited_record},
    }
    return res


async def delete_textcasts_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Textcasts)
    query = query.filter(and_(models.Textcasts.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        textcasts_deleted = record_to_delete.to_dict()
    else:
        textcasts_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"textcasts_deleted": textcasts_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res


async def put_collections_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutCollectionsId,
):
    id: str = raw_data.id
    owner_id: Union[int, float] = raw_data.owner_id
    name: str = raw_data.name
    description: str = raw_data.description
    is_public: Union[int, float] = raw_data.is_public
    cover_image_url: str = raw_data.cover_image_url
    collection_items: str = raw_data.collection_items
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.Collections)
    query = query.filter(and_(models.Collections.id == id))
    collections_edited_record = query.first()

    if collections_edited_record:
        for key, value in {
            "id": id,
            "name": name,
            "owner_id": owner_id,
            "is_public": is_public,
            "description": description,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "cover_image_url": cover_image_url,
            "collection_items": collection_items,
        }.items():
            setattr(collections_edited_record, key, value)

        db.commit()

        db.refresh(collections_edited_record)

        collections_edited_record = (
            collections_edited_record.to_dict()
            if hasattr(collections_edited_record, "to_dict")
            else vars(collections_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"collections_edited_record": collections_edited_record},
    }
    return res


async def delete_collections_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Collections)
    query = query.filter(and_(models.Collections.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        collections_deleted = record_to_delete.to_dict()
    else:
        collections_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"collections_deleted": collections_deleted},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def put_notifications_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutNotificationsId,
):
    id: str = raw_data.id
    recipient_id: Union[int, float] = raw_data.recipient_id
    sender_id: Union[int, float] = raw_data.sender_id
    type: str = raw_data.type
    payload: str = raw_data.payload
    is_read: Union[int, float] = raw_data.is_read
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Notifications)
    query = query.filter(and_(models.Notifications.id == id))
    notifications_edited_record = query.first()

    if notifications_edited_record:
        for key, value in {
            "id": id,
            "type": type,
            "is_read": is_read,
            "payload": payload,
            "sender_id": sender_id,
            "recipient_id": recipient_id,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(notifications_edited_record, key, value)

        db.commit()

        db.refresh(notifications_edited_record)

        notifications_edited_record = (
            notifications_edited_record.to_dict()
            if hasattr(notifications_edited_record, "to_dict")
            else vars(notifications_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_edited_record": notifications_edited_record},
    }
    return res


async def delete_notifications_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Notifications)
    query = query.filter(and_(models.Notifications.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        notifications_deleted = record_to_delete.to_dict()
    else:
        notifications_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_deleted": notifications_deleted},
    }
    return res


async def delete_comments_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Comments)
    query = query.filter(and_(models.Comments.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        comments_deleted = record_to_delete.to_dict()
    else:
        comments_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"comments_deleted": comments_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """s7DOpOVUTnKefS352uY3FXWXuDL0HvGYW6mG8VJFyOU=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res
