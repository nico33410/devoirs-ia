# Devoirs IA - Auth Endpoints
# Inscription, connexion, refresh token, reset password

import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Annotated
from urllib.parse import quote

import aiosmtplib
import bcrypt
import structlog
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.user import User

logger = structlog.get_logger()

router = APIRouter()

# Password hashing
# pwd_context removed - using bcrypt directly

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


# Schemas
class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenData(BaseModel):
    user_id: str | None = None


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str | None = None

    @field_validator("password")
    @classmethod
    def password_complexity(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Le mot de passe doit contenir au moins 8 caractères")
        if not re.search(r"[A-Z]", v):
            raise ValueError("Au moins une majuscule requise")
        if not re.search(r"[a-z]", v):
            raise ValueError("Au moins une minuscule requise")
        if not re.search(r"[0-9]", v):
            raise ValueError("Au moins un chiffre requis")
        if not re.search(r"[^A-Za-z0-9]", v):
            raise ValueError("Au moins un caractère spécial requis")
        return v


class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str | None
    is_active: bool
    is_verified: bool
    must_change_password: bool = False
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=8)
    new_password: str = Field(..., min_length=12)
    confirm_password: str

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v, info):
        if v != info.data.get("new_password"):
            raise ValueError("Les mots de passe ne correspondent pas")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    token: str
    new_password: str
    confirm_password: str

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v, info):
        if v != info.data.get("new_password"):
            raise ValueError("Les mots de passe ne correspondent pas")
        return v


# Password hashing
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(
        plain_password.encode("utf-8"), hashed_password.encode("utf-8")
    )


def get_password_hash(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def hash_reset_token(token: str) -> str:
    """Hache le token de réinitialisation avec bcrypt"""
    return bcrypt.hashpw(token.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_reset_token(token: str, token_hash: str) -> bool:
    """Vérifie un token contre son hash bcrypt"""
    return bcrypt.checkpw(token.encode("utf-8"), token_hash.encode("utf-8"))


# Utilities
def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Impossible de valider les identifiants",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM]
        )
        if payload.get("type") != "access":
            raise credentials_exception
        sub: str | None = payload.get("sub")
        if sub is None:
            raise credentials_exception
        try:
            user_id = uuid.UUID(sub)
        except (ValueError, AttributeError):
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise credentials_exception
    return user


# Routes
@router.post(
    "/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
async def register(user_data: UserCreate, db: Annotated[AsyncSession, Depends(get_db)]):
    """Inscription d'un nouveau parent"""
    try:
        # Vérifier email unique
        result = await db.execute(select(User).where(User.email == user_data.email))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cet email est déjà utilisé",
            )

        # Créer utilisateur
        user = User(
            email=user_data.email,
            password_hash=get_password_hash(user_data.password),
            full_name=user_data.full_name,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)

        return user
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Register error: %s", str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur interne lors de l'inscription",
        )


@router.post("/login", response_model=Token)
async def login(login_data: LoginRequest, db: Annotated[AsyncSession, Depends(get_db)]):
    """Connexion - retourne access + refresh token"""
    try:
        result = await db.execute(select(User).where(User.email == login_data.email))
        user = result.scalar_one_or_none()

        if not user or not verify_password(login_data.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Email ou mot de passe incorrect",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Compte désactivé",
            )

        # Mettre à jour last_login
        user.last_login_at = datetime.now(timezone.utc)
        await db.commit()

        # Générer tokens
        access_token = create_access_token({"sub": str(user.id), "email": user.email})
        refresh_token = create_refresh_token({"sub": str(user.id)})

        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Login error: %s", str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erreur interne lors de la connexion",
        )


async def _send_password_reset_email(email: str, token: str) -> None:
    """Envoie un email avec le lien de réinitialisation de mot de passe."""
    # Le lien porte token ET email : le frontend les lit depuis l'URL
    # (searchParams). Sans email dans le lien, le reset échoue en 422
    # « value is not a valid email address ».
    reset_url = (
        f"{settings.FRONTEND_URL}/reset-password"
        f"?token={token}&email={quote(email, safe='')}"
    )
    message = EmailMessage()
    message["From"] = settings.ALERT_FROM_EMAIL
    message["To"] = email
    message["Subject"] = "Réinitialisation de votre mot de passe - Devoirs IA"
    message.set_content(
        f"""\
Bonjour,

Vous avez demandé une réinitialisation de votre mot de passe sur Devoirs IA.

Cliquez sur le lien suivant pour choisir un nouveau mot de passe :
{reset_url}

Ce lien expirera dans 1 heure.

Si vous n'avez pas demandé cette réinitialisation, ignorez ce message.

Cordialement,
L'équipe Devoirs IA
"""
    )
    try:
        await aiosmtplib.send(
            message,
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            username=settings.SMTP_USER,
            password=settings.SMTP_PASSWORD,
            start_tls=settings.SMTP_USE_TLS,
        )
    except Exception as e:
        if settings.ENVIRONMENT == "development":
            # Dev : pas de SMTP → le lien COMPLET est loggué pour copie
            # directe (docker compose logs api), token ET email inclus.
            logger.warning(
                "Email non envoyé (mode développement) - lien de réinitialisation : %s",
                reset_url,
            )
        else:
            logger.error("Failed to send reset email: %s", str(e), exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Erreur lors de l'envoi de l'email de réinitialisation",
            )


@router.post("/forgot-password", status_code=status.HTTP_200_OK)
async def forgot_password(
    request: ForgotPasswordRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Demande de réinitialisation de mot de passe.

    Envoie un email avec un lien à usage unique pour réinitialiser le mot de passe.
    Retourne 200 même si l'email n'existe pas (pour éviter l'énumération d'emails).
    """
    result = await db.execute(select(User).where(User.email == request.email))
    user = result.scalar_one_or_none()

    if user is None:
        # Ne pas révéler si l'email existe ou non
        return {
            "message": "Si cet email existe, un lien de réinitialisation a été envoyé."
        }

    # Générer un token unique et aléatoire
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=1)

    # Stocker le hash du token (pas le token en clair)
    user.reset_token_hash = hash_reset_token(token)
    user.reset_token_expires = expires_at
    await db.commit()

    # Envoyer l'email
    await _send_password_reset_email(request.email, token)

    return {"message": "Si cet email existe, un lien de réinitialisation a été envoyé."}


@router.post("/reset-password", status_code=status.HTTP_204_NO_CONTENT)
async def reset_password(
    request: ResetPasswordRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Réinitialise le mot de passe avec un token valide."""
    # Chercher l'utilisateur par email d'abord (sécurité : le token est lié à un email)
    result = await db.execute(select(User).where(User.email == request.email))
    user = result.scalar_one_or_none()

    if not user or not user.reset_token_hash:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token invalide ou expiré",
        )

    # Vérifier que le token correspond au hash stocké pour CET utilisateur
    if not verify_reset_token(request.token, user.reset_token_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token invalide ou expiré",
        )

    # Vérifier que le token n'est pas expiré.
    # SQLite renvoie des datetimes NAÏfs (offset perdu au round-trip) :
    # normaliser en UTC avant comparaison, sinon TypeError naive/aware.
    expires_at = user.reset_token_expires
    if expires_at is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token expiré",
        )
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token expiré",
        )

    # Mettre à jour le mot de passe et supprimer le token (usage unique)
    user.password_hash = get_password_hash(request.new_password)
    user.reset_token_hash = None
    user.reset_token_expires = None
    await db.commit()


@router.post("/refresh", response_model=Token)
async def refresh_token(
    request: RefreshTokenRequest, db: Annotated[AsyncSession, Depends(get_db)]
):
    """Rafraîchir access token avec refresh token"""
    try:
        payload = jwt.decode(
            request.refresh_token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
        )
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Token invalide")
        user_id = payload.get("sub")
    except JWTError:
        raise HTTPException(status_code=401, detail="Token invalide ou expiré")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Utilisateur invalide")

    access_token = create_access_token({"sub": str(user.id), "email": user.email})
    new_refresh_token = create_refresh_token({"sub": str(user.id)})

    return Token(
        access_token=access_token,
        refresh_token=new_refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: Annotated[User, Depends(get_current_user)]):
    """Profil utilisateur connecté"""
    return current_user


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    request: ChangePasswordRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Changer le mot de passe (utilise pour first-login admin)"""
    if not verify_password(request.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mot de passe actuel incorrect",
        )

    current_user.password_hash = get_password_hash(request.new_password)
    current_user.must_change_password = False
    await db.commit()
