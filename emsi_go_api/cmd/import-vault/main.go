package main

import (
	"bufio"
	"context"
	"database/sql"
	"encoding/json"
	"flag"
	"fmt"
	"log/slog"
	"os"
	"strings"
	"time"

	"emsi_go_api/internal/config"
	"emsi_go_api/internal/database"
)

type channelRecord struct {
	ID              int64           `json:"id"`
	Name            string          `json:"name"`
	Type            int             `json:"type"`
	ParentChannelID int64           `json:"parentChannelId"`
	CanReply        bool            `json:"canReply"`
	IsVoiceChannel  bool            `json:"isVoiceChannel"`
	IsViewOnly      bool            `json:"isViewOnly"`
	IsSubscribe     bool            `json:"isSubscribe"`
	OrderID         int             `json:"orderId"`
	Raw             json.RawMessage `json:"-"`
}

type postRecord struct {
	ID                int64             `json:"id"`
	UserID            int64             `json:"userId"`
	UserName          string            `json:"userName"`
	UserNameColor     string            `json:"userNameColor"`
	PictureURL        string            `json:"pictureUrl"`
	Content           string            `json:"content"`
	ChannelID         int64             `json:"channelId"`
	AttachmentURL     string            `json:"attachmentUrl"`
	ReplyTo           json.RawMessage   `json:"replyTo"`
	ReplyToPost       json.RawMessage   `json:"replyToPost"`
	EmojiList         []json.RawMessage `json:"emojiList"`
	CreateDate        string            `json:"createDate"`
	UpdateDate        string            `json:"updateDate"`
	SourceChannelID   int64             `json:"_sourceChannelId"`
	SourceChannelName string            `json:"_sourceChannelName"`
	SubChannelInfo    struct {
		MessageCount int `json:"messageCount"`
	} `json:"subChannelInfo"`
	Raw json.RawMessage `json:"-"`
}

type emojiRecord struct {
	ID      int64           `json:"id"`
	Key     string          `json:"key"`
	Unified string          `json:"unified"`
	URL     string          `json:"url"`
	Count   int             `json:"count"`
	Raw     json.RawMessage `json:"-"`
}

func main() {
	channelsPath := flag.String("channels", "../emsi_data_vault/raw/emsi_channels_full.json", "channels JSON export path")
	postsPath := flag.String("posts", "../emsi_data_vault/raw/emsi_posts_all.jsonl", "posts JSONL export path")
	limit := flag.Int("limit", 0, "maximum posts to import; 0 imports all")
	dryRun := flag.Bool("dry-run", false, "parse files and print counts without writing to PostgreSQL")
	flag.Parse()

	logger := slog.New(slog.NewJSONHandler(os.Stdout, nil))

	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Minute)
	defer cancel()

	channels, err := readChannels(*channelsPath)
	if err != nil {
		logger.Error("read channels", "error", err)
		os.Exit(1)
	}

	if *dryRun {
		postCount, err := countPosts(*postsPath, *limit)
		if err != nil {
			logger.Error("count posts", "error", err)
			os.Exit(1)
		}
		logger.Info("dry run complete", "channels", len(channels), "posts", postCount)
		return
	}

	cfg := config.Load()
	db, err := database.Open(ctx, cfg.DatabaseURL)
	if err != nil {
		logger.Error("open database", "error", err)
		os.Exit(1)
	}
	defer db.Close()

	runID, err := startImportRun(ctx, db, "emsi_data_vault", fmt.Sprintf("channels=%s posts=%s", *channelsPath, *postsPath))
	if err != nil {
		logger.Error("start import run", "error", err)
		os.Exit(1)
	}

	imported, skipped, importErr := runImport(ctx, db, channels, *postsPath, *limit, logger)
	status := "succeeded"
	message := ""
	if importErr != nil {
		status = "failed"
		message = importErr.Error()
	}
	if err := finishImportRun(ctx, db, runID, status, imported, skipped, message); err != nil {
		logger.Error("finish import run", "error", err)
		os.Exit(1)
	}
	if importErr != nil {
		logger.Error("import failed", "error", importErr)
		os.Exit(1)
	}

	logger.Info("import complete", "channels", len(channels), "posts_imported", imported, "posts_skipped", skipped)
}

func runImport(ctx context.Context, db *sql.DB, channels []channelRecord, postsPath string, limit int, logger *slog.Logger) (int64, int64, error) {
	tx, err := db.BeginTx(ctx, nil)
	if err != nil {
		return 0, 0, err
	}
	defer func() {
		if err != nil {
			_ = tx.Rollback()
		}
	}()

	if err = importChannels(ctx, tx, channels); err != nil {
		return 0, 0, err
	}
	logger.Info("channels imported", "count", len(channels))

	imported, skipped, err := importPosts(ctx, tx, postsPath, limit)
	if err != nil {
		return imported, skipped, err
	}
	if err = backfillPostParents(ctx, tx); err != nil {
		return imported, skipped, err
	}
	if err = resetSequences(ctx, tx); err != nil {
		return imported, skipped, err
	}
	if err = tx.Commit(); err != nil {
		return imported, skipped, err
	}
	return imported, skipped, nil
}

func readChannels(path string) ([]channelRecord, error) {
	file, err := os.Open(path)
	if err != nil {
		return nil, err
	}
	defer file.Close()

	var envelope struct {
		Data []json.RawMessage `json:"data"`
	}
	if err := json.NewDecoder(file).Decode(&envelope); err != nil {
		return nil, err
	}

	channels := make([]channelRecord, 0, len(envelope.Data))
	for _, raw := range envelope.Data {
		var channel channelRecord
		if err := json.Unmarshal(raw, &channel); err != nil {
			return nil, err
		}
		channel.Raw = raw
		channels = append(channels, channel)
	}
	return channels, nil
}

func importChannels(ctx context.Context, tx *sql.Tx, channels []channelRecord) error {
	for _, channel := range channels {
		if channel.ID == 0 {
			continue
		}
		if _, err := tx.ExecContext(ctx, `
			INSERT INTO app.channels (
				id,
				legacy_channel_id,
				name,
				type,
				legacy_type,
				can_reply,
				is_view_only,
				is_subscribed,
				sort_order,
				raw
			)
			VALUES ($1, $1, $2, $3, $4, $5, $6, $7, $8, $9)
			ON CONFLICT (id) DO UPDATE SET
				legacy_channel_id = EXCLUDED.legacy_channel_id,
				name = EXCLUDED.name,
				type = EXCLUDED.type,
				legacy_type = EXCLUDED.legacy_type,
				can_reply = EXCLUDED.can_reply,
				is_view_only = EXCLUDED.is_view_only,
				is_subscribed = EXCLUDED.is_subscribed,
				sort_order = EXCLUDED.sort_order,
				raw = EXCLUDED.raw,
				updated_at = now()
		`, channel.ID, channel.Name, channelType(channel), channel.Type, channel.CanReply, channel.IsViewOnly, channel.IsSubscribe, channel.OrderID, []byte(channel.Raw)); err != nil {
			return err
		}
	}

	for _, channel := range channels {
		if channel.ID == 0 || channel.ParentChannelID == 0 {
			continue
		}
		if _, err := tx.ExecContext(ctx, `
			UPDATE app.channels AS child
			SET parent_channel_id = parent.id,
				updated_at = now()
			FROM app.channels AS parent
			WHERE child.legacy_channel_id = $1
			  AND parent.legacy_channel_id = $2
		`, channel.ID, channel.ParentChannelID); err != nil {
			return err
		}
	}

	return nil
}

func importPosts(ctx context.Context, tx *sql.Tx, path string, limit int) (int64, int64, error) {
	file, err := os.Open(path)
	if err != nil {
		return 0, 0, err
	}
	defer file.Close()

	scanner := bufio.NewScanner(file)
	scanner.Buffer(make([]byte, 0, 1024*1024), 16*1024*1024)

	var imported int64
	var skipped int64
	for scanner.Scan() {
		if limit > 0 && int(imported) >= limit {
			break
		}
		line := scanner.Bytes()
		if len(strings.TrimSpace(string(line))) == 0 {
			continue
		}

		var post postRecord
		raw := append([]byte(nil), line...)
		if err := json.Unmarshal(raw, &post); err != nil {
			skipped++
			continue
		}
		post.Raw = raw
		if post.ID == 0 {
			skipped++
			continue
		}

		channelID := post.SourceChannelID
		channelName := post.SourceChannelName
		if channelID == 0 {
			channelID = post.ChannelID
		}
		if channelID == 0 {
			skipped++
			continue
		}
		if err := ensureChannel(ctx, tx, channelID, channelName); err != nil {
			return imported, skipped, err
		}
		if post.UserID != 0 {
			if err := upsertUser(ctx, tx, post); err != nil {
				return imported, skipped, err
			}
		}
		if err := upsertPost(ctx, tx, post, channelID); err != nil {
			return imported, skipped, err
		}
		if err := upsertReactions(ctx, tx, post); err != nil {
			return imported, skipped, err
		}
		imported++
	}
	if err := scanner.Err(); err != nil {
		return imported, skipped, err
	}
	return imported, skipped, nil
}

func ensureChannel(ctx context.Context, tx *sql.Tx, channelID int64, name string) error {
	if name == "" {
		name = fmt.Sprintf("legacy-channel-%d", channelID)
	}
	_, err := tx.ExecContext(ctx, `
		INSERT INTO app.channels (id, legacy_channel_id, name, type)
		VALUES ($1, $1, $2, 'textChannel')
		ON CONFLICT (id) DO NOTHING
	`, channelID, name)
	return err
}

func upsertUser(ctx context.Context, tx *sql.Tx, post postRecord) error {
	raw, _ := json.Marshal(map[string]any{
		"userId":        post.UserID,
		"userName":      post.UserName,
		"userNameColor": post.UserNameColor,
		"pictureUrl":    post.PictureURL,
	})
	_, err := tx.ExecContext(ctx, `
		INSERT INTO app.users (id, legacy_user_id, username, username_color, picture_url, raw)
		VALUES ($1, $1, $2, $3, $4, $5)
		ON CONFLICT (id) DO UPDATE SET
			legacy_user_id = EXCLUDED.legacy_user_id,
			username = EXCLUDED.username,
			username_color = EXCLUDED.username_color,
			picture_url = EXCLUDED.picture_url,
			raw = EXCLUDED.raw,
			updated_at = now()
	`, post.UserID, post.UserName, post.UserNameColor, post.PictureURL, raw)
	return err
}

func upsertPost(ctx context.Context, tx *sql.Tx, post postRecord, channelID int64) error {
	createdAt := parseVaultTime(post.CreateDate)
	updatedAt := parseVaultTime(post.UpdateDate)
	if updatedAt.IsZero() {
		updatedAt = createdAt
	}

	var authorID any
	if post.UserID != 0 {
		authorID = post.UserID
	}

	_, err := tx.ExecContext(ctx, `
		INSERT INTO app.posts (
			id,
			legacy_post_id,
			channel_id,
			author_user_id,
			legacy_parent_post_id,
			content,
			attachment_url,
			reply_count,
			created_at,
			updated_at,
			raw
		)
		VALUES ($1, $1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
		ON CONFLICT (id) DO UPDATE SET
			legacy_post_id = EXCLUDED.legacy_post_id,
			channel_id = EXCLUDED.channel_id,
			author_user_id = EXCLUDED.author_user_id,
			legacy_parent_post_id = EXCLUDED.legacy_parent_post_id,
			content = EXCLUDED.content,
			attachment_url = EXCLUDED.attachment_url,
			reply_count = EXCLUDED.reply_count,
			created_at = EXCLUDED.created_at,
			updated_at = EXCLUDED.updated_at,
			raw = EXCLUDED.raw
	`, post.ID, channelID, authorID, replyToPostID(post), post.Content, post.AttachmentURL, post.SubChannelInfo.MessageCount, createdAt, updatedAt, []byte(post.Raw))
	return err
}

func upsertReactions(ctx context.Context, tx *sql.Tx, post postRecord) error {
	for _, raw := range post.EmojiList {
		var emoji emojiRecord
		if err := json.Unmarshal(raw, &emoji); err != nil {
			continue
		}
		emoji.Raw = raw
		if emoji.ID == 0 && emoji.Key == "" {
			continue
		}
		if _, err := tx.ExecContext(ctx, `
			INSERT INTO app.post_reaction_summaries (post_id, emoji_id, emoji_key, unified, url, count, raw)
			VALUES ($1, $2, $3, $4, $5, $6, $7)
			ON CONFLICT (post_id, emoji_id, emoji_key) DO UPDATE SET
				unified = EXCLUDED.unified,
				url = EXCLUDED.url,
				count = EXCLUDED.count,
				raw = EXCLUDED.raw,
				updated_at = now()
		`, post.ID, emoji.ID, emoji.Key, emoji.Unified, emoji.URL, emoji.Count, []byte(emoji.Raw)); err != nil {
			return err
		}
	}
	return nil
}

func backfillPostParents(ctx context.Context, tx *sql.Tx) error {
	_, err := tx.ExecContext(ctx, `
		UPDATE app.posts AS child
		SET parent_post_id = parent.id
		FROM app.posts AS parent
		WHERE child.legacy_parent_post_id = parent.legacy_post_id
		  AND child.parent_post_id IS DISTINCT FROM parent.id
	`)
	return err
}

func resetSequences(ctx context.Context, tx *sql.Tx) error {
	for _, table := range []string{"app.users", "app.channels", "app.posts"} {
		if _, err := tx.ExecContext(ctx, fmt.Sprintf(`
			SELECT setval(
				pg_get_serial_sequence('%s', 'id'),
				GREATEST((SELECT COALESCE(MAX(id), 1) FROM %s), 1),
				true
			)
		`, table, table)); err != nil {
			return err
		}
	}
	return nil
}

func startImportRun(ctx context.Context, db *sql.DB, sourceName, sourcePath string) (int64, error) {
	var id int64
	err := db.QueryRowContext(ctx, `
		INSERT INTO app.import_runs (source_name, source_path)
		VALUES ($1, $2)
		RETURNING id
	`, sourceName, sourcePath).Scan(&id)
	return id, err
}

func finishImportRun(ctx context.Context, db *sql.DB, id int64, status string, imported, skipped int64, message string) error {
	_, err := db.ExecContext(ctx, `
		UPDATE app.import_runs
		SET finished_at = now(),
			status = $2,
			imported_rows = $3,
			skipped_rows = $4,
			error_message = $5
		WHERE id = $1
	`, id, status, imported, skipped, message)
	return err
}

func countPosts(path string, limit int) (int, error) {
	file, err := os.Open(path)
	if err != nil {
		return 0, err
	}
	defer file.Close()

	scanner := bufio.NewScanner(file)
	scanner.Buffer(make([]byte, 0, 1024*1024), 16*1024*1024)
	count := 0
	for scanner.Scan() {
		if strings.TrimSpace(scanner.Text()) == "" {
			continue
		}
		count++
		if limit > 0 && count >= limit {
			break
		}
	}
	return count, scanner.Err()
}

func channelType(channel channelRecord) string {
	if channel.IsVoiceChannel {
		return "voiceRoom"
	}
	if channel.ParentChannelID == 0 {
		return "category"
	}
	return "textChannel"
}

func replyToPostID(post postRecord) any {
	if id := parseReplyID(post.ReplyToPost); id != 0 {
		return id
	}
	if id := parseReplyID(post.ReplyTo); id != 0 {
		return id
	}
	return nil
}

func parseReplyID(raw json.RawMessage) int64 {
	if len(raw) == 0 || string(raw) == "null" {
		return 0
	}

	var number int64
	if err := json.Unmarshal(raw, &number); err == nil {
		return number
	}

	var object struct {
		ID     int64 `json:"id"`
		PostID int64 `json:"postId"`
	}
	if err := json.Unmarshal(raw, &object); err != nil {
		return 0
	}
	if object.ID != 0 {
		return object.ID
	}
	return object.PostID
}

func parseVaultTime(value string) time.Time {
	value = strings.TrimSpace(value)
	if value == "" {
		return time.Now().UTC()
	}
	layouts := []string{
		time.RFC3339Nano,
		"2006-01-02T15:04:05.999999999",
		"2006-01-02T15:04:05",
	}
	for _, layout := range layouts {
		parsed, err := time.Parse(layout, value)
		if err == nil {
			return parsed.UTC()
		}
	}
	return time.Now().UTC()
}
