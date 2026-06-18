from flask import Flask, request, jsonify
from flask_cors import CORS
import threading
import time
import logging
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.config import settings
from app.training.trainer import local_trainer
from app.training.gradient_processor import gradient_processor

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

heartbeat_thread = None
heartbeat_running = False


def send_heartbeat_loop():
    global heartbeat_running
    while heartbeat_running:
        try:
            gradient_processor.send_heartbeat()
        except Exception as e:
            logger.warning(f"Heartbeat error: {e}")
        time.sleep(30)


@app.route("/")
def root():
    return {
        "message": f"Federated Learning Client - {settings.CENTER_NAME}",
        "center_id": settings.CENTER_ID,
        "status": "running",
        "training_status": local_trainer.get_training_status()
    }


@app.route("/health")
def health_check():
    return {"status": "healthy", "center_id": settings.CENTER_ID}


@app.route("/api/client/model/receive", methods=["POST"])
def receive_model():
    try:
        data = request.json
        encrypted_model = data.get("encrypted_model")
        round_number = data.get("round_number")
        model_version = data.get("model_version")

        if not encrypted_model:
            return jsonify({"success": False, "message": "No model data provided"}), 400

        success = gradient_processor.receive_global_model(
            encrypted_model=encrypted_model,
            round_number=round_number,
            model_version=model_version
        )

        if success:
            return jsonify({
                "success": True,
                "message": "Model received and loaded successfully",
                "round_number": round_number,
                "model_version": model_version
            })
        else:
            return jsonify({"success": False, "message": "Failed to load model"}), 500

    except Exception as e:
        logger.error(f"Error receiving model: {e}")
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/api/client/training/start", methods=["POST"])
def start_training():
    try:
        if local_trainer.is_training:
            return jsonify({
                "success": False,
                "message": "Training is already in progress"
            })

        data = request.json or {}
        round_number = data.get("round_number", local_trainer.current_round + 1)
        local_epochs = data.get("local_epochs")

        def train_and_upload():
            try:
                gradients, loss, accuracy, samples = local_trainer.train(
                    round_number=round_number,
                    local_epochs=local_epochs
                )

                success, message = gradient_processor.process_and_upload(
                    gradients=gradients,
                    round_number=round_number,
                    sample_count=samples,
                    local_loss=loss,
                    local_accuracy=accuracy
                )

                logger.info(f"Training round {round_number} completed. Upload: {success}")

            except Exception as e:
                logger.error(f"Training error: {e}")

        thread = threading.Thread(target=train_and_upload, daemon=True)
        thread.start()

        return jsonify({
            "success": True,
            "message": "Training started",
            "round_number": round_number
        })

    except Exception as e:
        logger.error(f"Error starting training: {e}")
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/api/client/training/status", methods=["GET"])
def get_training_status():
    return jsonify({
        "center_id": settings.CENTER_ID,
        "center_name": settings.CENTER_NAME,
        **local_trainer.get_training_status()
    })


@app.route("/api/client/gradients/send", methods=["POST"])
def send_gradients():
    try:
        if local_trainer.is_training:
            return jsonify({
                "success": False,
                "message": "Training is in progress, please wait"
            })

        data = request.json or {}
        round_number = data.get("round_number", local_trainer.current_round)

        if not local_trainer.training_history or local_trainer.training_history[-1]["round"] < round_number:
            return jsonify({
                "success": False,
                "message": "No training results available for this round"
            })

        last_training = local_trainer.training_history[-1]

        model_params = local_trainer.get_model_parameters()
        params_numpy = {k: v.cpu().numpy() for k, v in model_params.items()}

        initial_model = local_trainer._initial_params if hasattr(local_trainer, '_initial_params') else params_numpy

        gradients = {k: params_numpy[k] - initial_model[k] for k in params_numpy.keys()}

        success, message = gradient_processor.process_and_upload(
            gradients=gradients,
            round_number=round_number,
            sample_count=last_training["samples"],
            local_loss=last_training["loss"],
            local_accuracy=last_training["accuracy"]
        )

        return jsonify({
            "success": success,
            "message": message
        })

    except Exception as e:
        logger.error(f"Error sending gradients: {e}")
        return jsonify({"success": False, "message": str(e)}), 500


@app.before_first_request
def startup():
    global heartbeat_thread, heartbeat_running
    logger.info(f"Starting client {settings.CENTER_ID} on port {settings.PORT}")
    heartbeat_running = True
    heartbeat_thread = threading.Thread(target=send_heartbeat_loop, daemon=True)
    heartbeat_thread.start()


if __name__ == "__main__":
    cert_path = os.path.join(os.path.dirname(__file__), settings.TLS_CERT_PATH)
    key_path = os.path.join(os.path.dirname(__file__), settings.TLS_KEY_PATH)

    use_ssl = os.path.exists(cert_path) and os.path.exists(key_path)

    try:
        heartbeat_running = True
        heartbeat_thread = threading.Thread(target=send_heartbeat_loop, daemon=True)
        heartbeat_thread.start()

        if use_ssl:
            logger.info("Starting with TLS enabled")
            app.run(
                host="0.0.0.0",
                port=settings.PORT,
                ssl_context=(cert_path, key_path),
                debug=False,
                threaded=True
            )
        else:
            logger.warning("Starting without TLS - certificates not found")
            app.run(
                host="0.0.0.0",
                port=settings.PORT,
                debug=False,
                threaded=True
            )
    finally:
        heartbeat_running = False
