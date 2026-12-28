package com.theentity.wiki;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.net.Uri;
import android.util.Log;

import androidx.activity.result.ActivityResult;

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.ActivityCallback;
import com.getcapacitor.annotation.CapacitorPlugin;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;

/** Saves a backup through Android's own "save file" screen. Needs no storage permission. */
@CapacitorPlugin(name = "BackupFile")
public class BackupFilePlugin extends Plugin {
    private static final String TAG = "BackupFile";
    private static final String PENDING_FILE = "pending_backup.json";

    @PluginMethod
    public void save(PluginCall call) {
        String text = call.getString("text");
        String filename = call.getString("filename", "the-entity-wiki-backup.json");
        if (text == null || text.isEmpty()) {
            call.reject("Backup text is required.");
            return;
        }

        try (OutputStream output = new FileOutputStream(getPendingFile(), false)) {
            output.write(text.getBytes(StandardCharsets.UTF_8));
        } catch (IOException error) {
            getPendingFile().delete();
            call.reject("Could not prepare the backup file.", error);
            return;
        }
        // Capacitor puts the call's data in the saved instance state while the save screen is open.
        // Android crashes the app when that state is too large, so the text must not stay in it.
        call.getData().remove("text");

        Intent intent = new Intent(Intent.ACTION_CREATE_DOCUMENT);
        intent.addCategory(Intent.CATEGORY_OPENABLE);
        intent.setType("application/json");
        intent.putExtra(Intent.EXTRA_TITLE, filename);
        try {
            startActivityForResult(call, intent, "onLocationPicked");
        } catch (ActivityNotFoundException error) {
            getPendingFile().delete();
            call.reject("This device has no screen for saving files.", error);
        }
    }

    @ActivityCallback
    private void onLocationPicked(PluginCall call, ActivityResult result) {
        File pending = getPendingFile();
        Uri target = result.getData() != null ? result.getData().getData() : null;
        if (result.getResultCode() != Activity.RESULT_OK || target == null) {
            pending.delete();
            finish(call, false);
            return;
        }

        try (
            InputStream input = new FileInputStream(pending);
            OutputStream output = getContext().getContentResolver().openOutputStream(target, "wt")
        ) {
            if (output == null) throw new IOException("No output stream for the chosen location.");
            byte[] buffer = new byte[16 * 1024];
            int read;
            while ((read = input.read(buffer)) != -1) {
                output.write(buffer, 0, read);
            }
        } catch (Exception error) {
            Log.w(TAG, "Failed to write the backup file", error);
            if (call != null) call.reject("Could not write the backup file.", error);
            return;
        } finally {
            pending.delete();
        }
        finish(call, true);
    }

    private void finish(PluginCall call, boolean saved) {
        if (call == null) return;
        JSObject payload = new JSObject();
        payload.put("saved", saved);
        call.resolve(payload);
    }

    private File getPendingFile() {
        return new File(getContext().getCacheDir(), PENDING_FILE);
    }
}
