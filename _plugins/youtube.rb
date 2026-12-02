require "jekyll"
require "net/http"
require "json"
require "cgi"
require "fileutils"

# Renders a YouTube URL as a link titled with the video's title (via oEmbed).
class YouTube < Liquid::Tag
  CACHE_FILE = ".jekyll-cache/youtube-titles.json"
  CACHE_TTL = 7 * 24 * 60 * 60
  MAX_ERRORS = 3

  class << self
    def title(url)
      entry = cache[url]
      return entry["title"] if entry && Time.now.to_i - entry["fetched"] < CACHE_TTL

      title = fetch_title(url)
      if title
        cache[url] = { "title" => title, "fetched" => Time.now.to_i }
        @dirty = true
      end
      # A stale title beats none; fall back to the URL as a last resort.
      title || (entry && entry["title"]) || url
    end

    def save_cache
      return unless @dirty
      FileUtils.mkdir_p(File.dirname(CACHE_FILE))
      File.write(CACHE_FILE, JSON.pretty_generate(cache))
      @dirty = false
    end

    private

    def cache
      @cache ||= File.exist?(CACHE_FILE) ? JSON.parse(File.read(CACHE_FILE)) : {}
    rescue JSON::ParserError
      @cache = {}
    end

    def fetch_title(url)
      @failed ||= {}
      @errors ||= 0
      # Don't retry failed URLs, and stop fetching if YouTube is unreachable.
      return nil if @failed[url] || @errors >= MAX_ERRORS

      response = http.get("/oembed?" + URI.encode_www_form(url: url, format: "json"))
      @errors = 0
      return JSON.parse(response.body)["title"] if response.is_a?(Net::HTTPSuccess)

      warn_failed(url, "HTTP #{response.code}")
    rescue StandardError => e
      @errors += 1
      @http = nil
      warn_failed(url, "#{e.class}: #{e.message}")
    end

    def warn_failed(url, reason)
      @failed[url] = true
      Jekyll.logger.warn "YouTube:", "No title for #{url} (#{reason})"
      Jekyll.logger.warn "YouTube:", "Giving up on title lookups for this build." if @errors == MAX_ERRORS
      nil
    end

    # One keep-alive connection is reused for all lookups.
    def http
      @http ||= Net::HTTP.start("www.youtube.com", 443, use_ssl: true, open_timeout: 5, read_timeout: 5)
    end
  end

  def initialize(tag_name, content, tokens)
    super
    @content = content.strip
  end

  def render(context)
    url = context[@content].to_s.strip
    return "" if url.empty?

    %Q{<a href="#{CGI.escapeHTML(url)}">#{CGI.escapeHTML(YouTube.title(url))}</a>}
  end

  Liquid::Template.register_tag "youtube", self
end

Jekyll::Hooks.register(:site, :post_write) { YouTube.save_cache }
