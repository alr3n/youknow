# Connecting Facebook

There are two ways to publish. Start with A today. Set up B when you want posting to run itself.

## A. Post by hand (no developer account)

1. **Create the Page** at facebook.com/pages/create. Name: YouKnow. Category: Education. Bio: "The fact, plus the part everyone leaves out."
2. Upload `brand/profile.png` and `brand/cover.png`.
3. In `launch-pack`, every video has a cover and a caption file with its planned time.
4. Open [Meta Business Suite](https://business.facebook.com), create a reel, add the video, paste the caption, set the cover, **switch on the AI label**, and schedule it.
5. Tell the calendar, so automation can never post it again:

```bash
python yk.py posted yk003
```

If the name YouKnow is taken, or another brand uses it, pick a variation such as "YouKnow Daily" before you post anything. I have not checked trademarks.

## B. Automatic publishing (about 45 minutes, once)

You need: your own Facebook login with full control of the Page, and a link to a privacy policy.

### 1. Make the app
1. Go to [developers.facebook.com](https://developers.facebook.com), register, and choose **My Apps > Create App**.
2. Pick the use case **Manage everything on your Page**, then **Customize** it. Meta adds `business_management` and `pages_show_list` itself. Click **Add** next to: `pages_read_engagement`, `read_insights` and, when you are ready to publish, `pages_manage_posts`.
3. Under **App settings > Basic**, copy the **App ID** and **App secret**.

### 2. Get a login token
1. Open [Graph API Explorer](https://developers.facebook.com/tools/explorer) and select your app.
2. Add the four permissions above, press **Generate Access Token**, and tick your YouKnow Page.
3. Copy the token. It lasts a short time, so do steps 3 and 4 straight away.

### 3. Check your access first (changes nothing)

```bash
python yk.py fb-access
```

It lists the permissions, your roles on the Page, and whether you can post and read results. The studio only accepts the Page set as `page_id` in `config.yaml`.

### 4. Connect
On your own computer, in the project folder:

```bash
python yk.py connect
```

It asks for the App ID, App secret and token without showing them, swaps them for a long-lived Page token, and saves that in `.env` on your machine. Meta says these Page tokens [have no expiry date](https://developers.facebook.com/documentation/facebook-login/guides/access-tokens/get-long-lived), but changing your password or removing the app ends them.

**Never paste a token or the App secret into a chat.**

### 5. Test with a private draft

```bash
python yk.py fb-test --draft yk007
```

Find the draft in Meta Business Suite. Check the picture, sound, caption and AI label, then delete the draft.

### 6. Switch the app to Live
This matters: while an app is in Development mode, [its posts are visible only to people with a role on the app](https://developers.facebook.com/documentation/development/build-and-test/app-modes). Meta asks for an icon (use `brand/app-icon.png`), a privacy policy link and data deletion instructions. A free Google Sites page is enough to hold those.

You are only publishing to your own Page as the app's admin, and Meta's documentation says standard access covers people with a role on the app. So App Review should not be needed. If the dashboard asks for it anyway, keep using way A until it is granted.

### 7. Approve and schedule

```bash
python yk.py review
```

```bash
python yk.py push --dry-run
```

```bash
python yk.py push
```

Facebook keeps the schedule from then on, so your computer can be off.

## C. Optional: let GitHub run it daily

The job is off until you switch it on. Under **Settings > Secrets and variables > Actions**, add `FB_PAGE_ID` and `FB_PAGE_TOKEN` from your `.env`. On the **Variables** tab, add `YOUKNOW_DAILY` with the value `on`. The file `.github/workflows/daily.yml` then schedules what you approved and collects results every day. It has not been run yet, so start it once by hand from the Actions tab and read the log.

## When something goes wrong

| You see | Do this |
|---|---|
| "token is no longer valid" | Repeat steps 2 and 4 |
| "missing a permission" | Generate the token again with all four permissions ticked |
| `needs_check` in the calendar | An upload was interrupted. Look in Meta Business Suite first, so nothing goes out twice |
| "its publish time has passed" | `python yk.py plan --redo`, then push again |
| Only you can see the posts | The app is still in Development mode: step 6 |
