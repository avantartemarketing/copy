"""How gunicorn runs the app. Gunicorn reads this file by itself from the directory it starts in.

Threads, because nearly everything a request waits on is somewhere else: Claude for a minute or
more, Notion for about a second a row. With one request to a worker, two slow calls at once (the
page asks for two tweet rewrites together) left nothing to answer anything else, the host's
health check included. Render stops sending an instance its requests once the check has failed
for fifteen seconds, and answers them itself with an error page; after sixty it restarts the
instance, and whatever was in flight is lost.

One process, because V2 keeps each release's state in memory, written through to Notion, and
lets one change at a time into a release under a lock. A lock and a cache only hold within one
process; two would each believe their own copy.
"""
workers = 1
worker_class = "gthread"
threads = 16         # sixteen requests in hand at once, so a slow one no longer holds up the health check
timeout = 120        # a worker that stops reporting to the master is replaced; a long request no longer counts as that
keepalive = 120      # well above gunicorn's two seconds: a server that closes an idle connection as the proxy reuses it turns that request into a 502
