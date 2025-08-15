import React, { Component } from 'react';
import { View, Text, StyleSheet, TouchableOpacity } from 'react-native';
import PropTypes from 'prop-types';

export default class ColourDisplay extends Component {
  constructor(props) {
    super(props);
    this.state = {
      selectedMix: null, // State to track which mix is selected
    };
  }

  componentDidUpdate(prevProps) {
    // Check if any of the mix props or the colour prop have changed
    if (
      prevProps.colour !== this.props.colour ||
      prevProps.lighterMix !== this.props.lighterMix ||
      prevProps.actualMix !== this.props.actualMix ||
      prevProps.darkerMix !== this.props.darkerMix
    ) {
      // Reset the selectedMix state
      this.setState({ selectedMix: null });
    }
  }

  handleMixSelection = (mix) => {
    console.log('Selected Mix:', mix);
    this.setState({ selectedMix: mix });
  };

  render() {
    const { colour, lighterMix, actualMix, darkerMix } = this.props;
    console.log("Lighter Mix:", lighterMix);
    console.log("Actual Mix:", actualMix);
    console.log("Darker Mix:", darkerMix);
    const { selectedMix } = this.state;

    // Display selected mix or a default message
    const mixDisplay = selectedMix ? (
      <View style={styles.mixContainer}>
        <Text style={styles.header}>Mix Ratios:</Text>
        {Object.keys(selectedMix.ratios).map((color) => (
          <Text key={color} style={styles.mixText}>
            {color}: {Math.round(selectedMix.ratios[color] * 100)}%
          </Text>
        ))}
        <Text style={styles.colorValue}>
          Mixed Colour : {selectedMix.mixed_color.join(', ')}
        </Text>
      </View>
    ) : (
      <Text style={styles.header}>Please select a mix</Text>
    );

    return (
      <View style={styles.container}>
        {/* Buttons to select the mix */}
        <View style={styles.buttonContainer}>
          <TouchableOpacity
            style={[
              styles.button,
              selectedMix === lighterMix && styles.buttonSelected,
              !lighterMix && styles.buttonDisabled,
            ]}
            onPress={() => this.handleMixSelection(lighterMix)}
            disabled={!lighterMix}
          >
            <Text style={styles.buttonText}>Brighter Mix</Text>
          </TouchableOpacity>

          <TouchableOpacity
            style={[
              styles.button,
              selectedMix === actualMix && styles.buttonSelected,
              !actualMix && styles.buttonDisabled,
            ]}
            onPress={() => this.handleMixSelection(actualMix)}
            disabled={!actualMix}
          >
            <Text style={styles.buttonText}>Actual Mix</Text>
          </TouchableOpacity>

          <TouchableOpacity
            style={[
              styles.button,
              selectedMix === darkerMix && styles.buttonSelected,
              !darkerMix && styles.buttonDisabled,
            ]}
            onPress={() => this.handleMixSelection(darkerMix)}
            disabled={!darkerMix}
          >
            <Text style={styles.buttonText}>Darker Mix</Text>
          </TouchableOpacity>
        </View>

        {/* Selected Colour Display */}
        <View style={styles.selectedColourContainer}>
          <Text style={styles.header}>Selected Colour:</Text>
          {console.log("Selected Colour:", colour)}
          <View style={[styles.colourPreview, { backgroundColor: colour }]} />
          <Text style={styles.colourValue}>{colour}</Text>
        </View>

        {/* Display the selected mix */}
        {mixDisplay}
      </View>
    );
  }
}

ColourDisplay.propTypes = {
  colour: PropTypes.string.isRequired,
  lighterMix: PropTypes.shape({
    ratios: PropTypes.object.isRequired,
    mixed_color: PropTypes.arrayOf(PropTypes.number).isRequired,
  }),
  actualMix: PropTypes.shape({
    ratios: PropTypes.object.isRequired,
    mixed_color: PropTypes.arrayOf(PropTypes.number).isRequired,
  }),
  darkerMix: PropTypes.shape({
    ratios: PropTypes.object.isRequired,
    mixed_color: PropTypes.arrayOf(PropTypes.number).isRequired,
  }),
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    padding: 10,
    // backgroundColor: '#f5f5f5',
  },
  buttonContainer: {
    flexDirection: 'row', // Arrange buttons horizontally
    justifyContent: 'flex-start', // Start from the left
    alignItems: 'center',
    marginBottom: 10, // Space below buttons
    flexWrap: 'wrap', // Allow buttons to wrap if necessary
  },
  button: {
    backgroundColor: '#841584',
    paddingVertical: 13,
    paddingHorizontal: 10,
    borderRadius: 25,
    alignItems: 'center',
    marginRight: 5, // Space between buttons
    marginBottom: 10, // Space below buttons when wrapping
    marginLeft: 6.5,
  },
  buttonSelected: {
    backgroundColor: '#1E90FF',
  },
  buttonDisabled: {
    backgroundColor: '#ccc',
  },
  buttonText: {
    color: '#fff',
    fontSize: 16,
    textAlign: 'center',
    // Include your font styling here if you have a custom font
    // fontFamily: 'YourFontName',
  },
  selectedColourContainer: {
    alignItems: 'center',
    marginBottom: 20, // Space below color display
  },
  header: {
    fontSize: 24,
    fontWeight: 'bold',
    marginBottom: 10,
    textAlign: 'center', // Center the header text
  },
  colourPreview: {
    width: 100,
    height: 100,
    marginBottom: 10,
    borderWidth: 1,
    borderColor: '#ccc',
  },
  colourValue: {
    fontSize: 18,
    color: '#333',
    textAlign: 'center', // Center the color value text
  },
  mixContainer: {
    alignItems: 'center',
  },
  mixText: {
    fontSize: 16,
    color: '#666',
    marginVertical: 2, // Reduced vertical space between texts
  },
});
