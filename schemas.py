from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class Collections(BaseModel):
    owner_id: Optional[Union[int, float]]=None
    name: str
    description: Optional[str]=None
    is_public: Optional[Union[int, float]]=None
    cover_image_url: Optional[str]=None
    collection_items: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadCollections(BaseModel):
    owner_id: Optional[Union[int, float]]=None
    name: str
    description: Optional[str]=None
    is_public: Optional[Union[int, float]]=None
    cover_image_url: Optional[str]=None
    collection_items: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Comments(BaseModel):
    textcast_id: Optional[Union[int, float]]=None
    author_id: Optional[Union[int, float]]=None
    parent_comment_id: Optional[Union[int, float]]=None
    body: str
    reaction_counts: Optional[str]=None
    is_pinned: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadComments(BaseModel):
    textcast_id: Optional[Union[int, float]]=None
    author_id: Optional[Union[int, float]]=None
    parent_comment_id: Optional[Union[int, float]]=None
    body: str
    reaction_counts: Optional[str]=None
    is_pinned: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Follows(BaseModel):
    follower_id: Optional[Union[int, float]]=None
    followee_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadFollows(BaseModel):
    follower_id: Optional[Union[int, float]]=None
    followee_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Notifications(BaseModel):
    recipient_id: Optional[Union[int, float]]=None
    sender_id: Optional[Union[int, float]]=None
    type: str
    payload: Optional[str]=None
    is_read: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadNotifications(BaseModel):
    recipient_id: Optional[Union[int, float]]=None
    sender_id: Optional[Union[int, float]]=None
    type: str
    payload: Optional[str]=None
    is_read: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Profiles(BaseModel):
    user_id: Optional[Union[int, float]]=None
    username: str
    display_name: str
    bio: Optional[str]=None
    profile_theme: Optional[str]=None
    avatar_url: Optional[str]=None
    cover_image_url: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadProfiles(BaseModel):
    user_id: Optional[Union[int, float]]=None
    username: str
    display_name: str
    bio: Optional[str]=None
    profile_theme: Optional[str]=None
    avatar_url: Optional[str]=None
    cover_image_url: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Textcasts(BaseModel):
    author_id: Optional[Union[int, float]]=None
    title: str
    subtitle: Optional[str]=None
    cover_image_url: Optional[str]=None
    content_blocks: Optional[str]=None
    layout_template: Optional[str]=None
    background_texture: Optional[str]=None
    accent_color: Optional[str]=None
    genre_tags: Optional[str]=None
    mood_tags: Optional[str]=None
    status: Optional[str]=None
    read_time_minutes: Optional[Union[int, float]]=None
    published_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadTextcasts(BaseModel):
    author_id: Optional[Union[int, float]]=None
    title: str
    subtitle: Optional[str]=None
    cover_image_url: Optional[str]=None
    content_blocks: Optional[str]=None
    layout_template: Optional[str]=None
    background_texture: Optional[str]=None
    accent_color: Optional[str]=None
    genre_tags: Optional[str]=None
    mood_tags: Optional[str]=None
    status: Optional[str]=None
    read_time_minutes: Optional[Union[int, float]]=None
    published_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostNotifications(BaseModel):
    recipient_id: Optional[Union[int, float]]=None
    sender_id: Optional[Union[int, float]]=None
    type: str = Field(..., max_length=50)
    payload: Optional[str]=None
    is_read: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostProfiles(BaseModel):
    user_id: Optional[int]=None
    username: str = Field(..., max_length=50)
    display_name: str = Field(..., max_length=100)
    bio: Optional[str]=None
    profile_theme: Optional[str]=None
    avatar_url: Optional[str]=None
    cover_image_url: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutProfilesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[int]=None
    username: str = Field(..., max_length=50)
    display_name: str = Field(..., max_length=100)
    bio: Optional[str]=None
    profile_theme: Optional[str]=None
    avatar_url: Optional[str]=None
    cover_image_url: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostComments(BaseModel):
    textcast_id: Optional[int]=None
    author_id: Optional[int]=None
    parent_comment_id: Optional[int]=None
    body: str = Field(..., max_length=100)
    reaction_counts: Optional[str]=None
    is_pinned: Optional[int]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutCommentsId(BaseModel):
    id: str = Field(..., max_length=100)
    textcast_id: Optional[int]=None
    author_id: Optional[int]=None
    parent_comment_id: Optional[int]=None
    body: str = Field(..., max_length=100)
    reaction_counts: Optional[str]=None
    is_pinned: Optional[int]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostCollections(BaseModel):
    owner_id: Optional[int]=None
    name: str = Field(..., max_length=100)
    description: Optional[str]=None
    is_public: Optional[int]=None
    cover_image_url: Optional[str]=None
    collection_items: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostFollows(BaseModel):
    follower_id: Optional[int]=None
    followee_id: Optional[int]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutFollowsId(BaseModel):
    id: str = Field(..., max_length=100)
    follower_id: Optional[int]=None
    followee_id: Optional[int]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostTextcasts(BaseModel):
    author_id: Optional[Union[int, float]]=None
    title: str = Field(..., max_length=255)
    subtitle: Optional[str]=None
    cover_image_url: Optional[str]=None
    content_blocks: Optional[str]=None
    layout_template: Optional[str]=None
    background_texture: Optional[str]=None
    accent_color: Optional[str]=None
    genre_tags: Optional[str]=None
    mood_tags: Optional[str]=None
    status: Optional[str]=None
    read_time_minutes: Optional[Union[int, float]]=None
    published_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutTextcastsId(BaseModel):
    id: str = Field(..., max_length=100)
    author_id: Optional[Union[int, float]]=None
    title: str = Field(..., max_length=255)
    subtitle: Optional[str]=None
    cover_image_url: Optional[str]=None
    content_blocks: Optional[str]=None
    layout_template: Optional[str]=None
    background_texture: Optional[str]=None
    accent_color: Optional[str]=None
    genre_tags: Optional[str]=None
    mood_tags: Optional[str]=None
    status: Optional[str]=None
    read_time_minutes: Optional[Union[int, float]]=None
    published_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PutCollectionsId(BaseModel):
    id: str = Field(..., max_length=100)
    owner_id: Optional[Union[int, float]]=None
    name: str = Field(..., max_length=100)
    description: Optional[str]=None
    is_public: Optional[Union[int, float]]=None
    cover_image_url: Optional[str]=None
    collection_items: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutNotificationsId(BaseModel):
    id: str = Field(..., max_length=100)
    recipient_id: Optional[Union[int, float]]=None
    sender_id: Optional[Union[int, float]]=None
    type: str = Field(..., max_length=50)
    payload: Optional[str]=None
    is_read: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetNotificationsIdQueryParams(BaseModel):
    """Query parameter validation for get_notifications_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetTextcastsIdQueryParams(BaseModel):
    """Query parameter validation for get_textcasts_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetProfilesIdQueryParams(BaseModel):
    """Query parameter validation for get_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetCommentsIdQueryParams(BaseModel):
    """Query parameter validation for get_comments_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetFollowsIdQueryParams(BaseModel):
    """Query parameter validation for get_follows_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetCollectionsIdQueryParams(BaseModel):
    """Query parameter validation for get_collections_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteProfilesIdQueryParams(BaseModel):
    """Query parameter validation for delete_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteFollowsIdQueryParams(BaseModel):
    """Query parameter validation for delete_follows_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteTextcastsIdQueryParams(BaseModel):
    """Query parameter validation for delete_textcasts_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteCollectionsIdQueryParams(BaseModel):
    """Query parameter validation for delete_collections_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteNotificationsIdQueryParams(BaseModel):
    """Query parameter validation for delete_notifications_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteCommentsIdQueryParams(BaseModel):
    """Query parameter validation for delete_comments_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
