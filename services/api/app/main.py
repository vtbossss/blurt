import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from datetime import timedelta

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    blurts,
    books,
    checks,
    circles,
    covers,
    entries,
    feedback,
    friends,
    health,
    login,
    pins,
    profile,
    readers,
    recaps,
)
from app.api.speed import LimitSpeed, Speed
from app.api.usage import RecordUsage
from app.clients.covers import CoverClient
from app.clients.fake_sarvam import create_fake_sarvam
from app.clients.mail import FakeMail, Mail
from app.clients.open_library import OpenLibrary
from app.clients.sarvam import Sarvam
from app.clients.wikipedia import Wikipedia
from app.core.errors import add_error_handlers
from app.core.logs import set_up_logs
from app.core.settings import load_settings
from app.repositories.database import create_engine, create_sessions
from app.schemas.errors import ErrorResponse
from app.services import book_list, popular_books, usage
from app.services.app_feedback import SuggestionBox
from app.services.blurts import Window
from app.services.book_search import BookSearch
from app.services.covers import Covers
from app.services.idea_lists import IdeaWriter
from app.services.limits import (
    BlurtLimits,
    CheckLimits,
    CodeLimits,
    NewGuests,
    PhotoLimits,
    RecapLimits,
    SpeechLimits,
    SpoilerChecks,
)
from app.services.logins import Codes
from app.services.readers import KnownReaders
from app.services.recap_feedback import FeedbackBox
from app.services.recordings import Recordings
from app.services.saved_recaps import RecapMaker

set_up_logs()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = load_settings()
    app.state.engine = create_engine(settings.sqlalchemy_url)
    app.state.sessions = create_sessions(app.state.engine)
    app.state.max_recording_seconds = settings.max_recording_seconds
    app.state.speech_limits = SpeechLimits(
        each_reader=settings.daily_speech_seconds_per_reader,
        each_address=settings.daily_speech_seconds_per_address,
        everyone=settings.daily_speech_seconds,
        at_least=settings.min_counted_speech_seconds,
    )
    app.state.new_guests = NewGuests(settings.daily_guests_per_address)
    app.state.spoiler_checks = SpoilerChecks()
    app.state.speed = Speed(
        requests=settings.requests_per_minute_per_address,
        recordings=settings.recordings_per_minute_per_address,
        recordings_at_once=settings.recordings_at_once_per_address,
    )
    if settings.sarvam_mode == "fake":
        app.state.sarvam = create_fake_sarvam(settings.fake_sarvam)
    else:
        app.state.sarvam = Sarvam(
            settings.sarvam_api_key.get_secret_value(),
            backup_key=settings.sarvam_backup_key.get_secret_value(),
        )
    app.state.recordings = Recordings()
    app.state.recap_maker = RecapMaker(
        app.state.sarvam,
        app.state.sessions,
        RecapLimits(
            each_reader=settings.daily_recaps_per_reader,
            each_address=settings.daily_recaps_per_address,
            everyone=settings.daily_recaps,
        ),
        timedelta(hours=settings.session_gap_hours),
    )
    app.state.feedback_box = FeedbackBox(app.state.sessions)
    app.state.suggestion_box = SuggestionBox(app.state.sessions)
    app.state.covers = Covers(settings.covers_folder, CoverClient(), app.state.sessions)
    app.state.known_readers = KnownReaders()
    app.state.blurts_open = settings.blurts_open
    app.state.window = Window(app.state.sessions)
    app.state.blurt_limits = BlurtLimits()
    app.state.check_limits = CheckLimits()
    app.state.login_open = settings.login_open
    app.state.mail = (
        FakeMail()
        if settings.mail_mode == "fake"
        else Mail(settings.resend_api_key.get_secret_value(), settings.mail_from)
    )
    app.state.login_codes = Codes()
    app.state.code_limits = CodeLimits(
        each_email=settings.daily_codes_per_email,
        each_device=settings.daily_codes_per_device,
        each_address=settings.daily_codes_per_address,
        everyone=settings.daily_codes,
        seconds_between=settings.seconds_between_codes,
    )
    wikipedia = Wikipedia()
    app.state.idea_writer = IdeaWriter(
        app.state.sarvam, wikipedia, app.state.sessions, each_day=settings.daily_idea_lists
    )
    app.state.photo_limits = PhotoLimits(
        each_reader=settings.daily_photos_per_reader,
        each_address=settings.daily_photos_per_address,
        everyone=settings.daily_photos,
    )
    open_library = OpenLibrary(email=settings.open_library_email)
    app.state.book_search = BookSearch(open_library, app.state.sessions)
    await usage.delete_old(app.state.sessions)
    background = [
        asyncio.create_task(usage.delete_old_every_day(app.state.sessions)),
        asyncio.create_task(
            book_list.refresh_when_old(
                open_library,
                app.state.sessions,
                settings.book_list_refresh_days,
                popular_books.PICKED_IDS,
            )
        ),
    ]
    yield
    for task in background:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
    await app.state.idea_writer.close()
    await wikipedia.close()
    await app.state.mail.close()
    await app.state.sarvam.close()
    await app.state.book_search.close()
    await app.state.covers.close()
    await app.state.engine.dispose()


settings_at_start = load_settings()

app = FastAPI(
    title="Blurt API",
    version="0.1.0",
    lifespan=lifespan,
    openapi_url="/openapi.json" if settings_at_start.show_docs else None,
    # Tells the generated app client that every endpoint can answer with an error
    responses={"default": {"model": ErrorResponse, "description": "Error"}},
)
add_error_handlers(app)
# Before the usage rows, so a flood does not fill the database with them
app.add_middleware(LimitSpeed)
# After the error handlers, so it sees their answers
app.add_middleware(RecordUsage)
# Browsers block a web app from calling another address unless that address allows it.
# Keep this after the error handlers, so a browser can read our errors too
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings_at_start.allowed_origins,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(health.router)
app.include_router(readers.router)
app.include_router(login.router)
app.include_router(profile.router)
app.include_router(books.router)
app.include_router(entries.router)
app.include_router(recaps.router)
app.include_router(checks.router)
app.include_router(pins.router)
app.include_router(friends.router)
app.include_router(circles.router)
app.include_router(blurts.router)
app.include_router(feedback.router)
app.include_router(covers.router)
