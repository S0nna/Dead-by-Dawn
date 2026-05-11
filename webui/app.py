"""
Web UI for managing DBD League Bot data and configuration.
"""

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import json
import os
import sys
from typing import Dict, List, Any

# Add the src directory to the path so we can import our modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from data.killers import (
    KILLERS_BY_STAR, ROUND_SYSTEM, WORST_OF_THE_WORST,
    QUARTER_FINALS, SEMI_FINALS, FINALS, TOURNAMENT_KILLER_MAPS
)
from data.manager import (
    load_channels,
    save_channels,
    load_info_commands,
    save_info_commands,
)
from data.persistence import save_killer_data_to_file, load_killer_data_from_file

app = Flask(__name__)
app.secret_key = 'dbd-league-webui-secret-key'

# File paths
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHANNELS_FILE = os.path.join(PROJECT_ROOT, 'channels.txt')
KILLERS_FILE = os.path.join(PROJECT_ROOT, 'src', 'data', 'killers.py')

@app.route('/')
def index():
    """Main dashboard."""
    return render_template('index.html')

@app.route('/info-commands')
def info_commands():
    """Manage markdown content for info slash commands."""
    commands = load_info_commands()
    return render_template('info_commands.html', info_commands=commands)

@app.route('/update-info-command', methods=['POST'])
def update_info_command():
    """Update markdown content for an info slash command."""
    key = request.form.get('key', '').strip()
    value = request.form.get('value', '')

    if not key:
        flash('Command key is required', 'error')
        return redirect(url_for('info_commands'))

    commands = load_info_commands()
    if key not in commands:
        flash(f'Unknown command key: {key}', 'error')
        return redirect(url_for('info_commands'))

    commands[key] = value
    save_info_commands(commands)
    flash(f'Updated /{key} markdown content', 'success')
    return redirect(url_for('info_commands'))

@app.route('/channels')
def channels():
    """Manage channels."""
    channels_list = load_channels()
    return render_template('channels.html', channels=channels_list)

@app.route('/add-channel', methods=['POST'])
def add_channel():
    """Add a new channel."""
    channel = request.form.get('channel', '').strip()

    if not channel:
        flash('Channel name is required', 'error')
        return redirect(url_for('channels'))

    try:
        channels_list = load_channels()
        if channel not in channels_list:
            channels_list.append(channel)
            save_channels(channels_list)
            flash(f'Added channel: {channel}', 'success')
        else:
            flash('Channel already exists', 'warning')
    except Exception as e:
        flash(f'Error adding channel: {str(e)}', 'error')

    return redirect(url_for('channels'))

@app.route('/remove-channel/<channel>')
def remove_channel(channel):
    """Remove a channel."""
    try:
        channels_list = load_channels()
        if channel in channels_list:
            channels_list.remove(channel)
            save_channels(channels_list)
            flash(f'Removed channel: {channel}', 'success')
        else:
            flash('Channel not found', 'warning')
    except Exception as e:
        flash(f'Error removing channel: {str(e)}', 'error')

    return redirect(url_for('channels'))

@app.route('/killers')
def killers():
    """Manage killer data."""
    return render_template('killers.html',
                         killers_by_star=KILLERS_BY_STAR,
                         round_system=ROUND_SYSTEM,
                         worst_of_the_worst=WORST_OF_THE_WORST,
                         quarter_finals=QUARTER_FINALS,
                         semi_finals=SEMI_FINALS,
                         finals=FINALS,
                         tournament_maps=TOURNAMENT_KILLER_MAPS)

@app.route('/api/killers/star/<int:star>', methods=['GET', 'POST'])
def manage_star_killers(star):
    """Manage killers for a specific star rating - GET, POST, DELETE actions."""
    if request.method == 'GET':
        return jsonify(KILLERS_BY_STAR.get(star, []))
    
    elif request.method == 'POST':
        data = request.get_json()
        try:
            action = data.get('action')
            
            if action == 'add':
                killer_name = data.get('name')
                maps = data.get('maps', [])
                if not killer_name:
                    return jsonify({'success': False, 'error': 'Killer name required'}), 400
                if any(k['name'] == killer_name for k in KILLERS_BY_STAR[star]):
                    return jsonify({'success': False, 'error': 'Killer already exists'}), 400
                KILLERS_BY_STAR[star].append({'name': killer_name, 'maps': maps})
                save_killers_data()
                return jsonify({'success': True, 'message': f'Added {killer_name}'})
            
            elif action == 'remove':
                killer_name = data.get('name')
                if not killer_name:
                    return jsonify({'success': False, 'error': 'Killer name required'}), 400
                KILLERS_BY_STAR[star] = [k for k in KILLERS_BY_STAR[star] if k['name'] != killer_name]
                save_killers_data()
                return jsonify({'success': True, 'message': f'Removed {killer_name}'})
            
            elif action == 'update_maps':
                killer_name = data.get('name')
                maps = data.get('maps', [])
                for killer in KILLERS_BY_STAR[star]:
                    if killer['name'] == killer_name:
                        killer['maps'] = maps
                        save_killers_data()
                        return jsonify({'success': True, 'message': f'Updated maps for {killer_name}'})
                return jsonify({'success': False, 'error': 'Killer not found'}), 404
            
            else:
                return jsonify({'success': False, 'error': 'Invalid action'}), 400
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/killers/move-to-star', methods=['POST'])
def move_killer_to_star():
    """Move a killer from one star to another."""
    data = request.get_json()
    try:
        killer_name = data.get('name')
        from_star = int(data.get('from_star'))
        to_star = int(data.get('to_star'))
        maps = data.get('maps', [])
        
        if not killer_name or from_star < 1 or from_star > 5 or to_star < 1 or to_star > 5:
            return jsonify({'success': False, 'error': 'Invalid parameters'}), 400
        
        KILLERS_BY_STAR[from_star] = [k for k in KILLERS_BY_STAR[from_star] if k['name'] != killer_name]
        
        if any(k['name'] == killer_name for k in KILLERS_BY_STAR[to_star]):
            return jsonify({'success': False, 'error': 'Killer already in target star'}), 400
        
        KILLERS_BY_STAR[to_star].append({'name': killer_name, 'maps': maps})
        save_killers_data()
        return jsonify({'success': True, 'message': f'Moved {killer_name} from ★{from_star} to ★{to_star}'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/killers/worst-of-the-worst', methods=['GET', 'POST'])
def manage_worst_of_the_worst():
    """Manage worst of the worst killers."""
    global WORST_OF_THE_WORST
    
    if request.method == 'GET':
        return jsonify(WORST_OF_THE_WORST)
    
    elif request.method == 'POST':
        data = request.get_json()
        try:
            action = data.get('action')
            
            if action == 'add':
                killer_name = data.get('name')
                maps = data.get('maps', [])
                if not killer_name:
                    return jsonify({'success': False, 'error': 'Killer name required'}), 400
                if any(k['name'] == killer_name for k in WORST_OF_THE_WORST):
                    return jsonify({'success': False, 'error': 'Killer already exists'}), 400
                WORST_OF_THE_WORST.append({'name': killer_name, 'maps': maps})
                save_killers_data()
                return jsonify({'success': True, 'message': f'Added {killer_name}'})
            
            elif action == 'remove':
                killer_name = data.get('name')
                if not killer_name:
                    return jsonify({'success': False, 'error': 'Killer name required'}), 400
                WORST_OF_THE_WORST[:] = [k for k in WORST_OF_THE_WORST if k['name'] != killer_name]
                save_killers_data()
                return jsonify({'success': True, 'message': f'Removed {killer_name}'})
            
            elif action == 'update_maps':
                killer_name = data.get('name')
                maps = data.get('maps', [])
                for killer in WORST_OF_THE_WORST:
                    if killer['name'] == killer_name:
                        killer['maps'] = maps
                        save_killers_data()
                        return jsonify({'success': True, 'message': f'Updated maps for {killer_name}'})
                return jsonify({'success': False, 'error': 'Killer not found'}), 404
            
            else:
                return jsonify({'success': False, 'error': 'Invalid action'}), 400
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/killers/tournament/<tournament_type>', methods=['GET', 'POST'])
def manage_tournament_killers(tournament_type):
    """Manage tournament killer lists."""
    global QUARTER_FINALS, SEMI_FINALS, FINALS

    tournament_data = {
        'quarter_finals': QUARTER_FINALS,
        'semi_finals': SEMI_FINALS,
        'finals': FINALS
    }

    if tournament_type not in tournament_data:
        return jsonify({'error': 'Invalid tournament type'}), 400

    if request.method == 'GET':
        return jsonify(tournament_data[tournament_type])
    
    elif request.method == 'POST':
        data = request.get_json()
        try:
            action = data.get('action')
            killer_name = data.get('name')
            
            if action == 'add':
                if not killer_name:
                    return jsonify({'success': False, 'error': 'Killer name required'}), 400
                current_list = tournament_data[tournament_type]
                if killer_name in current_list:
                    return jsonify({'success': False, 'error': 'Already in tournament'}), 400
                current_list.append(killer_name)
                save_killers_data()
                return jsonify({'success': True, 'message': f'Added {killer_name}'})
            
            elif action == 'remove':
                if not killer_name:
                    return jsonify({'success': False, 'error': 'Killer name required'}), 400
                current_list = tournament_data[tournament_type]
                if killer_name not in current_list:
                    return jsonify({'success': False, 'error': 'Not found'}), 404
                current_list.remove(killer_name)
                save_killers_data()
                return jsonify({'success': True, 'message': f'Removed {killer_name}'})
            
            else:
                return jsonify({'success': False, 'error': 'Invalid action'}), 400
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/killers/tournament-maps/<killer>', methods=['GET', 'POST'])
def manage_tournament_maps(killer):
    """Manage tournament maps for a specific killer."""
    if request.method == 'GET':
        return jsonify(TOURNAMENT_KILLER_MAPS.get(killer, []))
    
    elif request.method == 'POST':
        data = request.get_json()
        try:
            maps = data.get('maps', [])
            if not maps:
                return jsonify({'success': False, 'error': 'Maps list cannot be empty'}), 400
            TOURNAMENT_KILLER_MAPS[killer] = maps
            save_killers_data()
            return jsonify({'success': True, 'message': f'Updated maps for {killer}'})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/killers/all-killers', methods=['GET'])
def get_all_killers():
    """Get all available killers from KILLERS_BY_STAR."""
    all_killers = []
    for star_killers in KILLERS_BY_STAR.values():
        for killer in star_killers:
            all_killers.append(killer['name'])
    return jsonify(sorted(list(set(all_killers))))

@app.route('/api/killers/round/<int:round_num>', methods=['GET', 'POST'])
def manage_round_killers(round_num):
    """Manage killers for a specific round."""
    if request.method == 'GET':
        return jsonify(ROUND_SYSTEM.get(round_num, []))
    
    elif request.method == 'POST':
        data = request.get_json()
        try:
            action = data.get('action')
            
            if action == 'add':
                killer_name = data.get('name')
                if not killer_name:
                    return jsonify({'success': False, 'error': 'Killer name required'}), 400
                if killer_name in ROUND_SYSTEM[round_num]:
                    return jsonify({'success': False, 'error': 'Already in round'}), 400
                ROUND_SYSTEM[round_num].append(killer_name)
                save_killers_data()
                return jsonify({'success': True, 'message': f'Added {killer_name}'})
            
            elif action == 'remove':
                killer_name = data.get('name')
                if not killer_name:
                    return jsonify({'success': False, 'error': 'Killer name required'}), 400
                if killer_name not in ROUND_SYSTEM[round_num]:
                    return jsonify({'success': False, 'error': 'Not found in round'}), 404
                ROUND_SYSTEM[round_num].remove(killer_name)
                save_killers_data()
                return jsonify({'success': True, 'message': f'Removed {killer_name}'})
            
            else:
                return jsonify({'success': False, 'error': 'Invalid action'}), 400
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

def save_killers_data():
    """Save the killers data to JSON file for dynamic bot reload."""
    save_killer_data_to_file()

if __name__ == '__main__':
    app.run(debug=False, host='0.0.0.0', port=5000, use_reloader=False)