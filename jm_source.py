"""JMFolio's interface to JMComic, through the jmcomic package. JMFolio calls nothing else of jmcomic.

INTERFACE is the version of the calls below. A JM component update carries its own copy of this module
with the jmcomic version it was checked with, and JMFolio uses a component only if its INTERFACE is
the one it was built for. This module has no user interface and no translated text: JMFolio turns the
error kinds below into messages.

Writes go only to the folder each download is given. jmcomic's logging is turned off, and it follows
the system proxy settings.
"""
from pathlib import Path
import re
import threading

# Imported here, not when first used: each copy of this module, the built-in one or a component's,
# stays with the jmcomic it was loaded with.
try:
    import jmcomic
    from jmcomic import jm_exception
    from jmcomic.jm_task_context import DownloadControl
except ImportError as error:
    # Without jmcomic JMFolio still opens as a library; every JM call raises Unavailable.
    jmcomic = jm_exception = DownloadControl = None
    MISSING = f"{type(error).__name__}: {error}"
else:
    MISSING = ""

INTERFACE = 1


class JmError(Exception):
    """Something JMComic or the connection to it did not allow."""


class NotFound(JmError):
    """No comic has this number, or only a logged-in account may see it."""


class Unreachable(JmError):
    """The site could not be reached or answered with something unexpected."""


class LoginFailed(JmError):
    """The account name or password was not accepted."""


class Cancelled(JmError):
    """The download was canceled."""


class Incomplete(JmError):
    """Some pages could not be downloaded."""


class Unavailable(JmError):
    """jmcomic could not be loaded, so JMFolio cannot use JMComic at all."""


def version():
    """The jmcomic version, or "" when it could not be loaded."""
    return getattr(jmcomic, "__version__", "") if jmcomic is not None else ""


class Control:
    """A cancel switch for when jmcomic is missing; nothing runs that could use it."""

    def __init__(self):
        self.is_cancelled = False

    def cancel(self, reason=""):
        self.is_cancelled = True


def new_control():
    """A cancel switch for one download: its cancel() stops the download between pages."""
    return DownloadControl() if DownloadControl is not None else Control()


def translate(error):
    """The JmError kind for an exception from jmcomic or the network below it."""
    if isinstance(error, JmError):
        return error
    if jm_exception is None:
        return Unavailable(MISSING)
    if isinstance(error, jm_exception.MissingAlbumPhotoException):
        return NotFound(str(error))
    if isinstance(error, jm_exception.DownloadCancelledException):
        return Cancelled(str(error))
    if isinstance(error, jm_exception.PartialDownloadFailedException):
        return Incomplete(str(error))
    return Unreachable(f"{type(error).__name__}: {error}")


def natural(name):
    return [int(part) if part.isdigit() else part.casefold() for part in re.split(r"(\d+)", name)]


def describe(album):
    """The details of a jmcomic album as plain values."""
    return {
        "number": str(album.album_id),
        "title": str(album.name or "").strip(),
        "authors": [str(a) for a in album.authors or []],
        "tags": [str(t) for t in album.tags or []],
        "works": [str(w) for w in album.works or []],
        "actors": [str(a) for a in album.actors or []],
        "chapters": len(album),
        "pages": int(album.page_count or 0),
        "published": str(album.pub_date or ""),
        "updated": "" if str(album.update_date or "0") == "0" else str(album.update_date),
        "description": str(album.description or "").strip(),
    }


class Source:
    """One session with JMComic: a client shared by lookups, searches, tests and downloads, and its login."""

    def __init__(self, image_threads=4):
        self.image_threads = image_threads
        self.user = None
        self._lock = threading.Lock()
        self._option = None

    def _settings(self, folder):
        return {
            "dir_rule": {"base_dir": str(folder), "rule": "Bd / Pindex"},
            "download": {"cache": True, "image": {"decode": True, "suffix": None},
                         "threading": {"image": self.image_threads, "photo": 1}},
            "client": {"retry_times": 2},
        }

    def client(self):
        if jmcomic is None:
            raise Unavailable(MISSING)
        with self._lock:
            if self._option is None:
                jmcomic.JmModuleConfig.disable_jm_log()
                # The session's option is never used to download, so its folder is never created.
                self._option = jmcomic.JmOption.construct(self._settings(Path.cwd() / "jmfolio-unused"))
            return self._option.build_jm_client()

    def lookup(self, number):
        try:
            return describe(self.client().get_album_detail(str(number)))
        except Exception as error:
            raise translate(error) from error

    def search(self, text, page=1):
        """Results as [{"number", "title", "author", "category"}] and the total count."""
        try:
            found = self.client().search_site(search_query=str(text), page=page)
            results = []
            for number, info in found.content:
                category = info.get("category") or {}
                results.append({"number": str(number), "title": str(info.get("name") or "").strip(),
                                "author": str(info.get("author") or "").strip(),
                                "category": str(category.get("title", "")) if isinstance(category, dict) else ""})
            return results, int(found.total or 0)
        except Exception as error:
            raise translate(error) from error

    def login(self, username, password):
        client = self.client()
        try:
            client.login(username, password)
        except jm_exception.RequestRetryAllFailException as error:
            raise Unreachable(str(error)) from error
        except jm_exception.JmcomicException as error:
            # The site answered, but not with a login.
            raise LoginFailed(str(error)) from error
        except Exception as error:
            raise Unreachable(f"{type(error).__name__}: {error}") from error
        self.user = username
        return username

    def logout(self):
        """Forget the login by starting a new session."""
        with self._lock:
            self._option = None
        self.user = None

    def test_catalog(self):
        """Read one page of public search results for a tag nearly every comic has; returns the total."""
        results, total = self.search("中文", 1)
        if not results:
            raise Unreachable("The catalog answered with no results.")
        return total

    def test_images(self, number, folder):
        """Read the details of number and download its first page into folder; returns that file."""
        try:
            client = self.client()
            album = client.get_album_detail(str(number))
            photo = client.get_photo_detail(album[0].photo_id)
            image = photo[0]
            target = Path(folder) / f"test{Path(image.filename).suffix or '.jpg'}"
            client.download_by_image_detail(image, str(target))
            return target
        except Exception as error:
            raise translate(error) from error

    def download(self, number, folder, progress=None, control=None):
        """Download the whole comic into folder. Returns (details, page files in reading order).

        progress(chapter, chapters, pages) is called from download threads after each page.
        control is a jmcomic DownloadControl; its cancel() stops the download.
        """
        client = self.client()
        option = jmcomic.JmOption.construct(self._settings(folder))
        state = {"pages": 0, "chapter": 0, "chapters": 0}
        lock = threading.Lock()

        class Downloader(jmcomic.JmDownloader):
            def create_client(self):
                # Share the session's client, and with it the login.
                return client

            def before_album(self, album):
                # A chapter's own number leads to the whole comic, which belongs under its own number.
                if str(album.album_id) != str(number):
                    raise NotFound(f"JM{number} is part of JM{album.album_id}")
                state["chapters"] = len(album)
                super().before_album(album)

            def before_photo(self, photo):
                with lock:
                    state["chapter"] += 1
                super().before_photo(photo)

            def after_image(self, image, img_save_path):
                super().after_image(image, img_save_path)
                with lock:
                    state["pages"] += 1
                    if progress:
                        progress(state["chapter"], state["chapters"], state["pages"])

        try:
            result = jmcomic.download_album(str(number), option, downloader=Downloader, control=control,
                                    check_exception=True, login=False)
        except Exception as error:
            raise translate(error) from error
        album = result[0] if isinstance(result, tuple) else result
        pages = []
        for photo in album:
            folder_of_chapter = Path(option.decide_image_save_dir(photo, ensure_exists=False))
            files = sorted((p for p in folder_of_chapter.iterdir() if p.is_file()), key=lambda p: natural(p.name)) \
                if folder_of_chapter.is_dir() else []
            if len(files) != len(photo):
                raise Incomplete(f"chapter {photo.index}: {len(files)} of {len(photo)} pages")
            pages.extend(files)
        if not pages:
            raise Incomplete("no pages")
        return describe(album), pages
